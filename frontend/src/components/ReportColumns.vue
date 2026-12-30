<template>
	<BottomSheet
		v-model="open"
		title="Columns"
		subtitle="A total adds up by the other columns"
		wide
	>
		<ReportFieldPicker
			v-if="picking"
			class="px-5 pb-5 pt-2"
			:doctype="recipe.doctype"
			@pick="add"
			@close="picking = false"
		/>
		<form v-else :id="id" class="flex flex-col gap-3 px-5 pb-5 pt-2" @submit.prevent="apply">
			<p v-if="failed" role="alert" class="text-base text-ink-red-7">{{ failed }}</p>
			<div
				v-for="(row, index) in rows"
				:key="row.key"
				class="flex flex-wrap items-center gap-2 border-t border-outline-gray-1 pt-3 first:border-t-0 first:pt-0"
			>
				<input
					v-model.trim="row.label"
					class="field min-w-[9rem] !w-auto flex-1"
					maxlength="80"
					required
					:aria-label="`Column ${index + 1}: heading`"
				/>
				<input
					v-if="!row.path"
					v-model.trim="row.formula"
					class="field min-w-[12rem] !w-auto flex-[1.5] font-mono"
					maxlength="300"
					required
					autocomplete="off"
					spellcheck="false"
					placeholder="sum(items.base_amount) / sum(items.qty)"
					:aria-label="`Column ${index + 1}: formula`"
				/>
				<select
					v-else
					v-model="row.how"
					class="field !w-44"
					:aria-label="`Column ${index + 1}: ${row.label} shown as`"
				>
					<option v-for="[value, label] in ways(row)" :key="value" :value="value">
						{{ label }}
					</option>
				</select>
				<div class="flex shrink-0">
					<button
						v-for="step in [-1, 1]"
						:key="step"
						type="button"
						class="tap grid size-9 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2 disabled:opacity-30"
						:aria-label="`Move ${row.label} ${step < 0 ? 'left' : 'right'}`"
						:disabled="!rows[index + step]"
						@click="move(index, step)"
					>
						<component
							:is="step < 0 ? LucideArrowUp : LucideArrowDown"
							class="size-4"
						/>
					</button>
					<button
						type="button"
						class="tap grid size-9 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2"
						:aria-label="`Remove ${row.label}`"
						@click="rows.splice(index, 1)"
					>
						<LucideX class="size-4" />
					</button>
				</div>
			</div>
			<p v-if="!rows.length" class="py-2 text-base text-ink-gray-6">
				No columns yet. Add the first one.
			</p>
			<div v-if="rows.length < MAX" class="flex flex-wrap gap-1">
				<button type="button" class="add" @click="picking = true">
					<LucidePlus class="size-4" /> Add field
				</button>
				<button type="button" class="add" @click="addFormula('count()', 'Number')">
					<LucideHash class="size-4" /> Add a count
				</button>
				<button type="button" class="add" @click="addFormula('', 'Formula')">
					<LucideSigma class="size-4" /> Add formula
				</button>
			</div>
		</form>
		<template v-if="!picking" #footer>
			<footer
				class="flex shrink-0 justify-end gap-2 border-t border-outline-gray-1 px-4 py-3"
			>
				<Button
					variant="solid"
					size="lg"
					class="btn-lg"
					type="submit"
					:form="id"
					:loading="busy"
					:disabled="!rows.length"
					>Show report</Button
				>
			</footer>
		</template>
	</BottomSheet>
</template>

<script setup>
// A report's columns: which, in what order, under what heading, and whether each is a total.
import { Button } from "frappe-ui";
import { ref, watch } from "vue";
import LucideArrowDown from "~icons/lucide/arrow-down";
import LucideArrowUp from "~icons/lucide/arrow-up";
import BottomSheet from "@/components/BottomSheet.vue";
import ReportFieldPicker from "@/components/ReportFieldPicker.vue";
import { errorText } from "@/utils/api";
import { describe, isDate, isNumber, splitValue } from "@/utils/report";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	recipe: { type: Object, required: true },
	// shows the changed recipe; it throws when the server refuses it
	show: { type: Function, required: true },
});

const MAX = 20; // the server's limit (sales_one/report_recipe.py)
const id = "report-columns";
const rows = ref([]);
const picking = ref(false);
const failed = ref("");
const busy = ref(false);
let key = 0;

// "how" is a total (sum, avg…) or a period (month…), or "" for each value
const PERIODS = [
	["", "Each time"],
	["day", "By day"],
	["month", "By month"],
	["quarter", "By quarter"],
	["year", "By year"],
];
const NUMBER = [
	["", "Each value"],
	["sum", "Sum"],
	["avg", "Average"],
];
function ways(row) {
	const most = [
		["min", isDate(row.kind) ? "Earliest" : "Smallest"],
		["max", isDate(row.kind) ? "Latest" : "Largest"],
	];
	const count = ["count", "Count different"];
	if (isNumber(row.kind)) return [...NUMBER, ...most, count];
	if (isDate(row.kind))
		return [
			...(row.kind === "date" ? [["", "Each day"], ...PERIODS.slice(2)] : PERIODS),
			...most,
			count,
		];
	return [["", "Each value"], count];
}

function add(field) {
	rows.value.push({
		key: ++key,
		label: field.label,
		path: field.value,
		kind: field.kind,
		how: "",
	});
	picking.value = false;
}
const addFormula = (formula, label) => rows.value.push({ key: ++key, label, formula, path: "" });

function move(index, step) {
	const [row] = rows.value.splice(index, 1);
	rows.value.splice(index + step, 0, row);
}

function written(row) {
	if (!row.path) return { value: row.formula, label: row.label };
	if (PERIODS.some(([period]) => period && period === row.how))
		return { value: row.path, label: row.label, by: row.how };
	return { value: row.how ? `${row.how}(${row.path})` : row.path, label: row.label };
}

async function apply() {
	busy.value = true;
	failed.value = "";
	const columns = rows.value.map(written);
	// the sort stays on its column wherever that went, and goes when the column did
	const { sort } = props.recipe;
	const place = sort ? rows.value.findIndex((row) => row.was === sort.column) : -1;
	try {
		await props.show({
			...props.recipe,
			columns,
			sort: place < 0 ? null : { ...sort, column: place },
		});
		open.value = false;
	} catch (e) {
		failed.value = errorText(e, "The report couldn't be shown. Try again.");
	} finally {
		busy.value = false;
	}
}

async function start(value) {
	if (!value) return;
	failed.value = "";
	rows.value = [];
	const { doctype, columns } = props.recipe;
	picking.value = !columns.length;
	const parts = columns.map((column) => splitValue(column.value));
	try {
		const known = await describe(doctype, parts.map((part) => part.path).filter(Boolean));
		rows.value = columns.map((column, was) => ({
			key: ++key,
			was,
			label: column.label,
			path: parts[was].path,
			formula: column.value,
			kind: known[parts[was].path]?.kind,
			how: parts[was].total || column.by || "",
		}));
	} catch (e) {
		failed.value = errorText(e, "The columns couldn't be loaded. Close this and try again.");
	}
}
// at once too: the first report is made with this sheet already open
watch(open, start, { immediate: true });
</script>

<style scoped>
.add {
	@apply flex items-center gap-1.5 rounded-control px-2 py-1.5 text-sm font-medium text-brand-ink hover:bg-surface-gray-2;
}
</style>
