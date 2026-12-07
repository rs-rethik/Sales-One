<template>
	<BottomSheet v-model="open" title="Send a contact">
		<div class="flex flex-col gap-3 px-5 pb-5">
			<FormField v-slot="{ id }" label="Search contacts">
				<input
					:id="id"
					v-model="text"
					type="search"
					class="field"
					placeholder="Name, mobile or email"
					autocomplete="off"
				/>
			</FormField>
			<p v-if="error" class="text-sm text-ink-red-6" role="alert">{{ error }}</p>
			<p v-else-if="searching" class="text-sm text-ink-gray-6">Searching…</p>
			<p v-else-if="text.trim() && !rows.length" class="text-sm text-ink-gray-6">
				No contacts match "{{ text.trim() }}".
			</p>
			<p v-else-if="!text.trim()" class="text-sm text-ink-gray-6">
				Type a name or number to find a contact.
			</p>
			<ul class="-mx-2 flex flex-col">
				<li v-for="row in rows" :key="row.name">
					<button
						type="button"
						class="flex w-full items-center gap-3 rounded-lg px-2 py-2 text-left hover:bg-surface-gray-2 disabled:cursor-not-allowed disabled:opacity-50"
						:class="picked?.name === row.name && 'bg-wa-pill hover:bg-wa-pill'"
						:disabled="!row.mobile_no"
						:aria-pressed="picked?.name === row.name"
						@click="picked = row"
					>
						<span
							class="grid size-10 shrink-0 place-items-center rounded-full bg-surface-gray-2 text-sm font-semibold text-ink-gray-7"
							aria-hidden="true"
							>{{ initials(row.full_name) }}</span
						>
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{
								row.full_name
							}}</span>
							<span class="truncate text-sm text-ink-gray-6">{{
								rowLine(row)
							}}</span>
						</span>
					</button>
				</li>
			</ul>
			<button
				type="button"
				class="h-11 rounded-full bg-wa-green text-base font-medium text-white disabled:opacity-50"
				:disabled="!picked || sending"
				@click="send"
			>
				{{ sending ? "Sending…" : picked ? `Send ${picked.full_name}` : "Pick a contact" }}
			</button>
		</div>
	</BottomSheet>
</template>

<script setup>
// Send a contact from the CRM as text: the name, the company and the number. WhatsApp's own
// contact card needs Pranera Connect to send one.
import { ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import FormField from "@/components/FormField.vue";
import { errorText, get } from "@/utils/api";
import { phoneText } from "@/utils/chat";
import { initials } from "@/utils/format";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({ send: { type: Function, required: true } });

const text = ref("");
const rows = ref([]);
const picked = ref(null);
const searching = ref(false);
const sending = ref(false);
const error = ref("");
let timer = null;
let asked = 0;

function rowLine(row) {
	if (!row.mobile_no) return "No mobile number";
	return [numberText(row.mobile_no), row.company_name].filter(Boolean).join(" · ");
}

// numbers are saved as typed; a 10-digit Indian mobile gets its +91
function numberText(value) {
	const digits = String(value || "").replace(/\D/g, "");
	return phoneText(digits.length === 10 ? `91${digits}` : digits);
}

async function search() {
	const query = text.value.trim();
	const id = ++asked;
	error.value = "";
	if (!query) {
		rows.value = [];
		return;
	}
	searching.value = true;
	try {
		const found = await get("sales_one.api.create.search_contacts", { text: query });
		if (id === asked) rows.value = found;
	} catch (e) {
		if (id === asked) error.value = errorText(e, "Contacts couldn't be searched. Try again.");
	} finally {
		if (id === asked) searching.value = false;
	}
}

async function send() {
	const c = picked.value;
	const lines = [`👤 ${c.full_name}`];
	if (c.designation || c.company_name)
		lines.push([c.designation, c.company_name].filter(Boolean).join(", "));
	lines.push(numberText(c.mobile_no));
	if (c.email_id) lines.push(c.email_id);
	sending.value = true;
	const sent = await props.send(lines.join("\n"));
	sending.value = false;
	if (sent) open.value = false;
}

watch(text, () => {
	clearTimeout(timer);
	picked.value = null;
	timer = setTimeout(search, 250);
});
watch(open, (now) => {
	if (!now) return;
	text.value = "";
	rows.value = [];
	picked.value = null;
});
</script>
