<template>
	<aside
		class="flex w-[18.75rem] shrink-0 flex-col gap-4 overflow-y-auto border-l border-outline-gray-1 bg-surface-base p-3.5 text-sm text-ink-gray-7"
		aria-label="Deal and customer"
	>
		<p v-if="error" class="text-ink-gray-8">{{ error }}</p>
		<div v-else-if="!data" class="flex flex-col gap-3" aria-busy="true">
			<div class="skeleton h-24" />
			<div class="skeleton h-16" />
			<div class="skeleton h-16" />
		</div>
		<template v-else>
			<section v-if="record" class="rounded-field border border-brand bg-brand-soft p-3">
				<h2 class="panel-label !text-brand-ink">Linked</h2>
				<p v-if="record.hidden">Linked to a {{ word }} you can't open.</p>
				<template v-else>
					<p class="text-base font-bold text-ink-gray-9">{{ record.name }}</p>
					<p class="flex justify-between gap-3 text-ink-gray-8">
						{{ record.status }}
						<strong v-if="record.value" class="tabular-nums text-ink-gray-9">{{
							money(record.value, record.currency || "INR")
						}}</strong>
					</p>
					<p>
						{{ [record.title, record.owner_name].filter(Boolean).join(" · ") }}
					</p>
					<router-link
						:to="{ name: isDeal ? 'Deal' : 'Lead', params: { name: record.name } }"
						class="mt-1 inline-block font-semibold text-brand-ink hover:underline"
						>Open {{ word }}</router-link
					>
				</template>
			</section>
			<section v-else class="rounded-field border border-outline-gray-2 p-3">
				<h2 class="panel-label">Not linked</h2>
				<p>This chat has no lead or deal yet. Link it in Pranera Connect.</p>
			</section>

			<section v-if="customer">
				<h2 class="panel-label">Customer</h2>
				<router-link
					:to="{ name: 'Customer', params: { name: customer.name } }"
					class="font-semibold text-ink-gray-9 hover:underline"
					>{{ customer.customer_name }}</router-link
				>
				<p v-if="customer.gstin">GSTIN {{ customer.gstin }}</p>
				<p v-if="customer.long_overdue > 0" class="font-semibold text-ink-amber-8">
					{{ rupees(customer.long_overdue) }} overdue for 60+ days
				</p>
			</section>

			<section v-if="customer?.contacts.length">
				<h2 class="panel-label">Contacts</h2>
				<p
					v-for="person in customer.contacts.slice(0, 5)"
					:key="person.name"
					class="border-b border-outline-gray-1 py-1.5 first-of-type:pt-0"
				>
					<strong class="font-semibold text-ink-gray-9">{{
						person.full_name || person.name
					}}</strong>
					<template v-if="person.designation"> · {{ person.designation }}</template>
					<span v-if="person.mobile_no" class="block tabular-nums">{{
						person.mobile_no
					}}</span>
				</p>
			</section>

			<section v-if="data.tasks.length">
				<h2 class="panel-label">Open tasks</h2>
				<label
					v-for="task in data.tasks"
					:key="task.name"
					class="flex cursor-pointer items-start gap-2 py-1 text-ink-gray-9"
				>
					<input
						type="checkbox"
						class="mt-0.5 rounded"
						:checked="false"
						:disabled="busy === task.name"
						@change="done(task, $event)"
					/>
					<span
						>{{ task.title
						}}<template v-if="task.due_date">
							· {{ dueText(task.due_date) }}</template
						></span
					>
				</label>
			</section>

			<section>
				<h2 class="panel-label">Files in this chat</h2>
				<p v-if="!files.length">No files yet.</p>
				<a
					v-for="file in files"
					:key="file.name"
					:href="`/api/method/periskope_connector.api.inbox.media?message=${encodeURIComponent(
						file.name
					)}`"
					target="_blank"
					rel="noopener"
					class="block truncate py-1 text-ink-gray-9 hover:underline"
					>{{ file.media_filename || KINDS[file.message_type] || "Document" }}</a
				>
			</section>
		</template>
	</aside>
</template>

<script setup>
// A laptop's third column beside an open chat: its deal, customer, contacts, tasks and files.
import { computed, ref, watch } from "vue";
import { refreshCounts } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { dueText, money, rupees } from "@/utils/format";
import { toast } from "@/utils/toast";

const props = defineProps({ name: { type: String, required: true } });
const KINDS = { image: "Photo", video: "Video" };

const data = ref(null);
const error = ref("");
const busy = ref(null);
const record = computed(() => data.value?.record);
const customer = computed(() => data.value?.customer);
const isDeal = computed(() => record.value?.doctype === "CRM Deal");
const word = computed(() => (isDeal.value ? "deal" : "lead"));
const files = computed(() => [...data.value.docs, ...data.value.media].slice(0, 8));

watch(
	() => props.name,
	async (name) => {
		data.value = null;
		error.value = "";
		try {
			const result = await get("sales_one.api.chat.get_chat_panel", { chat: name });
			if (name === props.name) data.value = result;
		} catch (e) {
			if (name === props.name) error.value = errorText(e, "The details couldn't be loaded.");
		}
	},
	{ immediate: true }
);

async function done(task, event) {
	busy.value = task.name;
	try {
		await post("sales_one.api.today.complete_task", { task: task.name });
		data.value.tasks = data.value.tasks.filter((row) => row.name !== task.name);
		toast.success(`Done: ${task.title}`);
		refreshCounts().catch(() => {});
	} catch (e) {
		event.target.checked = false;
		toast.error(errorText(e, "The task couldn't be changed. Try again."));
	} finally {
		busy.value = null;
	}
}
</script>

<style scoped>
.panel-label {
	@apply pb-1 text-xs font-semibold uppercase tracking-[0.08em] text-ink-gray-6;
}
</style>
