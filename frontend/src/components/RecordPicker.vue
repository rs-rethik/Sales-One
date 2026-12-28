<template>
	<div class="flex flex-col gap-2">
		<div
			v-if="modelValue"
			class="flex items-center gap-3 rounded-field border border-outline-gray-2 bg-surface-base px-3 py-2"
		>
			<InitialsAvatar :name="modelValue.title" size="sm" />
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="truncate text-base text-ink-gray-9">{{ modelValue.title }}</span>
				<span class="text-sm text-ink-gray-6">{{ kind(modelValue.doctype) }}</span>
			</span>
			<button
				type="button"
				class="rounded-control px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
				@click="emit('update:modelValue', null)"
			>
				Change
			</button>
		</div>
		<template v-else>
			<input
				:id="id"
				v-model="text"
				type="search"
				class="field"
				:placeholder="
					customers ? 'Search customers, deals and leads' : 'Search your deals and leads'
				"
				autocomplete="off"
			/>
			<ul v-if="rows.length" class="panel flex flex-col">
				<li v-for="row in rows" :key="`${row.doctype}-${row.name}`">
					<button
						type="button"
						class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2.5 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="pick(row)"
					>
						<InitialsAvatar :name="row.title" size="sm" />
						<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
							row.title
						}}</span>
						<span class="shrink-0 text-sm text-ink-gray-5">
							{{ [kind(row.doctype), row.status].filter(Boolean).join(" · ") }}
						</span>
					</button>
				</li>
			</ul>
			<p v-else-if="text.trim() && !loading" class="text-sm text-ink-gray-6">
				{{ customers ? "No customer, deal or lead matches." : "No deal or lead matches." }}
			</p>
		</template>
	</div>
</template>

<script setup>
import { ref, watch } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import { get } from "@/utils/api";

// v-model: { doctype, name, title } — a deal or a lead, and with `customers` also a customer.
const props = defineProps({
	modelValue: { type: Object, default: null },
	id: { type: String, default: undefined },
	customers: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue"]);
const text = ref("");
const rows = ref([]);
const loading = ref(false);
let timer = null;

const kind = (doctype) => ({ "CRM Deal": "Deal", Customer: "Customer" }[doctype] || "Lead");

watch(text, (value) => {
	clearTimeout(timer);
	if (!value.trim()) {
		rows.value = [];
		return;
	}
	timer = setTimeout(async () => {
		loading.value = true;
		try {
			const found = await get("sales_one.api.search.search_everything", {
				text: value.trim(),
			});
			rows.value = [
				...(props.customers ? found.customers : []).map((c) => ({
					doctype: "Customer",
					name: c.name,
					title: c.customer_name || c.name,
					status: c.territory,
				})),
				...found.deals.map((d) => ({
					doctype: "CRM Deal",
					name: d.name,
					title: d.organization || d.lead_name || d.name,
					status: d.status,
				})),
				...found.leads.map((l) => ({
					doctype: "CRM Lead",
					name: l.name,
					title: l.lead_name || l.organization || l.name,
					status: l.status,
				})),
			];
		} catch {
			rows.value = [];
		} finally {
			loading.value = false;
		}
	}, 250);
});

function pick(row) {
	emit("update:modelValue", { doctype: row.doctype, name: row.name, title: row.title });
	text.value = "";
	rows.value = [];
}
</script>
