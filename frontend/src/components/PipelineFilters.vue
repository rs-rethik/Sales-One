<template>
	<BottomSheet v-model="open" title="Filters" subtitle="Records that match all of these" wide>
		<form :id="id" class="flex flex-col gap-3 px-5 pb-5 pt-2" @submit.prevent="apply">
			<p v-if="failed" role="alert" class="text-base text-ink-red-7">{{ failed }}</p>
			<div
				v-for="(row, index) in rows"
				:key="row.key"
				class="grid grid-cols-[1fr_9rem_1.3fr_2.25rem] items-center gap-2"
			>
				<select
					v-model="row.field"
					class="field"
					:aria-label="`Filter ${index + 1}: field`"
					@change="reset(row)"
				>
					<option
						v-for="field in fields[doctype]"
						:key="field.field"
						:value="field.field"
					>
						{{ field.label }}
					</option>
				</select>
				<select
					v-model="row.operator"
					class="field"
					:aria-label="`Filter ${index + 1}: condition`"
					@change="row.value = ''"
				>
					<option v-for="op in fieldOf(row).operators" :key="op" :value="op">
						{{ operatorLabel(fieldOf(row).kind, op) }}
					</option>
				</select>
				<select
					v-if="choicesOf(row)"
					v-model="row.value"
					class="field"
					required
					:aria-label="`Filter ${index + 1}: value`"
				>
					<option value="" disabled>Pick one</option>
					<option v-for="o in choicesOf(row)" :key="o.value" :value="o.value">
						{{ o.label }}
					</option>
				</select>
				<input
					v-else-if="needsValue(row.operator)"
					v-model.trim="row.value"
					class="field"
					required
					:type="{ number: 'number', date: 'date' }[fieldOf(row).kind] || 'text'"
					:step="fieldOf(row).kind === 'number' ? 'any' : undefined"
					autocomplete="off"
					:aria-label="`Filter ${index + 1}: value`"
				/>
				<span v-else />
				<button
					type="button"
					class="tap grid size-9 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2"
					:aria-label="`Remove filter ${index + 1}`"
					@click="rows.splice(index, 1)"
				>
					<LucideX class="size-4" />
				</button>
			</div>
			<p v-if="!rows.length && !failed" class="py-2 text-base text-ink-gray-6">
				No filters. Add one to narrow the list.
			</p>
			<button
				v-if="fields[doctype].length && rows.length < MAX"
				type="button"
				class="tap flex items-center gap-1.5 self-start rounded-control px-2 py-1.5 text-sm font-medium text-brand-ink hover:bg-surface-gray-2"
				@click="add"
			>
				<LucidePlus class="size-4" /> Add filter
			</button>
		</form>
		<template #footer>
			<footer
				class="flex shrink-0 justify-end gap-2 border-t border-outline-gray-1 px-4 py-3"
			>
				<Button v-if="rows.length" size="lg" class="btn-lg" @click="rows = []"
					>Clear all</Button
				>
				<Button variant="solid" size="lg" class="btn-lg" type="submit" :form="id"
					>Apply</Button
				>
			</footer>
		</template>
	</BottomSheet>
</template>

<script setup>
// The Pipeline's filters, set like Frappe's own: a field, a condition and a value on each row.
import { Button } from "frappe-ui";
import { ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import { errorText } from "@/utils/api";
import {
	TIMESPANS,
	fields,
	listOf,
	loadFields,
	needsValue,
	operatorLabel,
} from "@/utils/pipelineView";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({ doctype: { type: String, required: true } });

const MAX = 10; // the server's limit (sales_one/pipeline_filters.py)
const id = "pipeline-filters";
const rows = ref([]);
const failed = ref("");
let key = 0;

const spans = TIMESPANS.map((value) => ({ value, label: value }));
const fieldOf = (row) => fields[props.doctype].find((f) => f.field === row.field) || {};
function choicesOf(row) {
	if (row.operator === "within") return spans;
	return fieldOf(row).kind === "pick" && needsValue(row.operator) ? fieldOf(row).options : null;
}

function add() {
	const used = new Set(rows.value.map((row) => row.field));
	const field =
		fields[props.doctype].find((f) => !used.has(f.field)) || fields[props.doctype][0];
	const row = { key: ++key, field: field.field };
	reset(row);
	rows.value.push(row);
}
function reset(row) {
	row.operator = fieldOf(row).operators[0];
	row.value = "";
}

function apply() {
	listOf(props.doctype).filters = rows.value.map((row) => [
		row.field,
		row.operator,
		needsValue(row.operator) ? String(row.value) : "",
	]);
	open.value = false;
}

watch(open, async (value) => {
	if (!value) return;
	failed.value = "";
	rows.value = [];
	try {
		await loadFields(props.doctype);
	} catch (e) {
		failed.value = errorText(e, "The filters couldn't be loaded. Close this and try again.");
		return;
	}
	rows.value = listOf(props.doctype).filters.map(([field, operator, saved]) => ({
		key: ++key,
		field,
		operator,
		value: saved,
	}));
	if (!rows.value.length) add();
});
</script>
