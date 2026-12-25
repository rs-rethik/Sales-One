<template>
	<div class="flex flex-col gap-2">
		<div
			v-if="modelValue"
			class="flex items-center gap-3 rounded-field border border-outline-gray-2 bg-surface-base px-3 py-2"
		>
			<InitialsAvatar :name="modelValue.title" size="sm" />
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="truncate text-base text-ink-gray-9">{{ modelValue.title }}</span>
				<span class="truncate text-sm text-ink-gray-6">{{
					kindLabel(modelValue.doctype)
				}}</span>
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
				:placeholder="placeholder"
				autocomplete="off"
			/>
			<ul v-if="rows.length" class="panel flex flex-col">
				<li v-for="row in rows" :key="row.name">
					<button
						type="button"
						class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2.5 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="pick(row)"
					>
						<InitialsAvatar :name="row.customer_name" size="sm" />
						<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
							row.customer_name
						}}</span>
						<span class="shrink-0 text-sm text-ink-gray-5">{{ row.territory }}</span>
					</button>
				</li>
			</ul>
			<p v-else-if="text.trim() && !loading" class="text-sm text-ink-gray-6">
				No customer matches.
			</p>
		</template>
	</div>
</template>

<script setup>
import { ref, watch } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import { get } from "@/utils/api";

// v-model: { doctype, name, title } — a customer, or the deal or lead the form was opened from.
defineProps({
	modelValue: { type: Object, default: null },
	id: { type: String, default: undefined },
	placeholder: { type: String, default: "Search customers" },
});
const emit = defineEmits(["update:modelValue"]);
const text = ref("");
const rows = ref([]);
const loading = ref(false);
let timer = null;

const kindLabel = (doctype) => ({ "CRM Deal": "Deal", "CRM Lead": "Lead" }[doctype] || "Customer");

watch(text, (value) => {
	clearTimeout(timer);
	if (!value.trim()) {
		rows.value = [];
		return;
	}
	timer = setTimeout(async () => {
		loading.value = true;
		try {
			rows.value = (
				await get("sales_one.api.customers.search_customers", { text: value.trim() })
			).rows.slice(0, 6);
		} catch {
			rows.value = [];
		} finally {
			loading.value = false;
		}
	}, 250);
});

function pick(row) {
	emit("update:modelValue", { doctype: "Customer", name: row.name, title: row.customer_name });
	text.value = "";
	rows.value = [];
}
</script>
