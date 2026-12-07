<template>
	<BottomSheet v-model="open" title="Forward to" :subtitle="subtitle">
		<div class="flex min-h-0 flex-col gap-3 px-5 pb-5">
			<FormField v-slot="{ id }" label="Search chats">
				<input
					:id="id"
					v-model="text"
					type="search"
					class="field"
					placeholder="Name or number"
					autocomplete="off"
				/>
			</FormField>
			<p v-if="error" class="text-sm text-ink-red-6" role="alert">{{ error }}</p>
			<p v-else-if="loading && !rows.length" class="text-sm text-ink-gray-6">Loading…</p>
			<p v-else-if="!rows.length" class="text-sm text-ink-gray-6">
				{{
					text.trim()
						? `No chats match "${text.trim()}".`
						: "No other chats on this number."
				}}
			</p>
			<ul class="-mx-2 flex max-h-[45dvh] flex-col overflow-y-auto">
				<li v-for="row in rows" :key="row.name">
					<button
						type="button"
						class="flex w-full items-center gap-3 rounded-lg px-2 py-2 text-left hover:bg-surface-gray-2"
						role="checkbox"
						:aria-checked="picked.has(row.name)"
						@click="toggle(row)"
					>
						<span
							class="grid size-10 shrink-0 place-items-center rounded-full text-sm font-semibold"
							:class="
								picked.has(row.name)
									? 'bg-wa-green text-white'
									: 'bg-surface-gray-2 text-ink-gray-7'
							"
							aria-hidden="true"
						>
							<LucideCheck v-if="picked.has(row.name)" class="size-5" />
							<LucideUsers v-else-if="row.is_group" class="size-5" />
							<template v-else>{{ initials(row.title) }}</template>
						</span>
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{ row.title }}</span>
							<span class="truncate text-sm text-ink-gray-6">{{
								row.is_group ? "Group" : phoneText(contactNumber(row))
							}}</span>
						</span>
					</button>
				</li>
			</ul>
			<button
				type="button"
				class="h-11 shrink-0 rounded-full bg-wa-green text-base font-medium text-white disabled:opacity-50"
				:disabled="!picked.size || sending"
				@click="send"
			>
				{{ label }}
			</button>
		</div>
	</BottomSheet>
</template>

<script setup>
// Forward one WhatsApp message to other chats. Periskope forwards only inside one WhatsApp number,
// so the list is the chats of the message's own number.
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import FormField from "@/components/FormField.vue";
import { errorText, get, post } from "@/utils/api";
import { contactNumber, phoneText } from "@/utils/chat";
import { initials } from "@/utils/format";

const MAX = 20;
const WAIT_MS = 250;

const props = defineProps({
	// the message to forward, and the chat it is in
	message: { type: Object, default: null },
	chat: { type: Object, required: true },
});
// done(text): what happened, for the chat to show
const emit = defineEmits(["done"]);
const open = defineModel({ type: Boolean, default: false });

const text = ref("");
const rows = ref([]);
const picked = ref(new Map());
const loading = ref(false);
const sending = ref(false);
const error = ref("");
let timer = null;
let request = 0;

const subtitle = computed(() =>
	props.chat.number_label ? `Chats on ${props.chat.number_label}` : "Chats on this number"
);
const label = computed(() => {
	if (sending.value) return "Forwarding…";
	const count = picked.value.size;
	if (!count) return "Pick a chat";
	return count === 1 ? "Forward to 1 chat" : `Forward to ${count} chats`;
});

watch(open, (now) => {
	if (!now) return;
	text.value = "";
	picked.value = new Map();
	error.value = "";
	load();
});
watch(text, () => {
	clearTimeout(timer);
	timer = setTimeout(load, WAIT_MS);
});

async function load() {
	const id = ++request;
	loading.value = true;
	try {
		const result = await get("sales_one.api.chat.get_chats", {
			number: props.chat.whatsapp_number,
			search: text.value.trim() || undefined,
		});
		if (id !== request) return;
		rows.value = result.chats.filter((row) => row.name !== props.chat.name);
	} catch (e) {
		if (id === request) error.value = errorText(e, "The chats couldn't be loaded.");
	} finally {
		if (id === request) loading.value = false;
	}
}

function toggle(row) {
	const next = new Map(picked.value);
	if (next.has(row.name)) next.delete(row.name);
	else if (next.size < MAX) next.set(row.name, row);
	else error.value = `Pick up to ${MAX} chats.`;
	picked.value = next;
}

async function send() {
	sending.value = true;
	error.value = "";
	try {
		const { results } = await post("periskope_connector.api.message_actions.forward", {
			message: props.message.name,
			chats: [...picked.value.keys()],
		});
		const failed = results.filter((r) => !r.ok).map((r) => r.title);
		if (failed.length) {
			error.value = `Not forwarded to ${failed.join(", ")}. Try again.`;
			return;
		}
		open.value = false;
		emit(
			"done",
			results.length === 1
				? `Forwarded to ${results[0].title}`
				: `Forwarded to ${results.length} chats`
		);
	} catch (e) {
		error.value = errorText(e, "The message wasn't forwarded. Try again.");
	} finally {
		sending.value = false;
	}
}
</script>
