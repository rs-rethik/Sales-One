<template>
	<BottomSheet v-model="open" title="Filters" subtitle="Records that match all of these" wide>
		<form :id="id" class="flex flex-col gap-3 px-5 pb-5 pt-2" @submit.prevent="apply">
			<p v-if="failed" role="alert" class="text-base text-ink-red-7">{{ failed }}</p>
			<div v-for="(row, index) in rows" :key="row.key" class="flex flex-col gap-2">
				<div class="grid grid-cols-[1fr_9rem_1.3fr_2.25rem] items-center gap-2">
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
						@change="clearValue(row)"
					>
						<option v-for="op in fieldOf(row).operators" :key="op" :value="op">
							{{ operatorLabel(fieldOf(row).kind, op) }}
						</option>
					</select>
					<!-- one or more of the field's values, ticked below -->
					<button
						v-if="picks(row)"
						type="button"
						class="field flex items-center gap-2 text-left"
						:aria-expanded="row.open"
						:aria-label="`Filter ${index + 1}: value`"
						@click="row.open = !row.open"
					>
						<span
							class="min-w-0 flex-1 truncate"
							:class="row.value.length ? 'text-ink-gray-9' : 'text-ink-gray-5'"
							>{{ picked(row) || "Pick one or more" }}</span
						>
						<LucideChevronDown
							class="size-4 shrink-0 text-ink-gray-5 transition-transform"
							:class="row.open && 'rotate-180'"
							aria-hidden="true"
						/>
					</button>
					<select
						v-else-if="row.operator === 'within'"
						v-model="row.value"
						class="field"
						required
						:aria-label="`Filter ${index + 1}: value`"
					>
						<option value="" disabled>Pick one</option>
						<option v-for="span in TIMESPANS" :key="span" :value="span">
							{{ span }}
						</option>
					</select>
					<DateField
						v-else-if="needsValue(row.operator) && fieldOf(row).kind === 'date'"
						v-model="row.value"
						:label="`Filter ${index + 1}: value`"
					/>
					<input
						v-else-if="needsValue(row.operator)"
						v-model.trim="row.value"
						class="field"
						required
						:type="fieldOf(row).kind === 'number' ? 'number' : 'text'"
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
				<div
					v-if="picks(row) && row.open"
					class="flex max-h-44 flex-wrap gap-1.5 overflow-y-auto rounded-field bg-surface-gray-1 p-2.5"
					role="group"
					:aria-label="`Filter ${index + 1}: choices`"
				>
					<button
						v-for="option in fieldOf(row).options"
						:key="option.value"
						type="button"
						class="tap flex min-h-9 items-center gap-1.5 rounded-full border px-3 py-1 text-sm font-medium"
						:class="
							row.value.includes(option.value)
								? 'border-transparent bg-brand-soft text-brand-ink'
								: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2'
						"
						:aria-pressed="row.value.includes(option.value)"
						@click="toggle(row, option.value)"
					>
						<LucideCheck
							v-if="row.value.includes(option.value)"
							class="size-3.5"
							aria-hidden="true"
						/>
						{{ option.label }}
					</button>
					<p v-if="!fieldOf(row).options.length" class="p-1 text-sm text-ink-gray-6">
						None of your records has this filled in.
					</p>
				</div>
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
				<Button v-if="rows.length" size="lg" class="btn-lg" @click="clearAll"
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
import DateField from "@/components/DateField.vue";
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

const fieldOf = (row) => fields[props.doctype].find((f) => f.field === row.field) || {};
const picks = (row) => fieldOf(row).kind === "pick" && needsValue(row.operator);
const picked = (row) =>
	fieldOf(row)
		.options.filter((option) => row.value.includes(option.value))
		.map((option) => option.label)
		.join(", ");
function toggle(row, value) {
	failed.value = "";
	row.value = row.value.includes(value)
		? row.value.filter((one) => one !== value)
		: [...row.value, value];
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
	clearValue(row);
}
// "is" to "is not" keeps what was picked
function clearValue(row) {
	if (!picks(row)) row.value = "";
	else if (!Array.isArray(row.value)) row.value = [];
	row.open = picks(row) && !row.value.length;
}

// at once, as on the page: there is nothing left to apply
function clearAll() {
	listOf(props.doctype).filters = [];
	open.value = false;
}

function apply() {
	const empty = rows.value.find((row) => picks(row) && !row.value.length);
	failed.value = empty ? `Pick at least one ${fieldOf(empty).label.toLowerCase()}.` : "";
	if (empty) return (empty.open = true);
	// the other values are the browser's to ask for (required); a date field is ours
	const undated = rows.value.find(
		(row) => fieldOf(row).kind === "date" && needsValue(row.operator) && !row.value
	);
	if (undated) return (failed.value = `Pick the ${fieldOf(undated).label.toLowerCase()}.`);
	listOf(props.doctype).filters = rows.value.map((row) => [
		row.field,
		row.operator,
		picks(row) ? [...row.value] : needsValue(row.operator) ? String(row.value) : "",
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
		open: false,
	}));
	if (!rows.value.length) add();
});
</script>
