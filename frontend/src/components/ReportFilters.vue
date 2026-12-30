<template>
	<BottomSheet v-model="open" title="Filters" subtitle="Records that match all of these" wide>
		<ReportFieldPicker
			v-if="picking"
			class="px-5 pb-5 pt-2"
			:doctype="recipe.doctype"
			@pick="add"
			@close="picking = false"
		/>
		<form v-else :id="id" class="flex flex-col gap-3 px-5 pb-5 pt-2" @submit.prevent="apply">
			<p v-if="failed" role="alert" class="text-base text-ink-red-7">{{ failed }}</p>
			<div v-for="(row, index) in rows" :key="row.key" class="flex flex-col gap-2">
				<div class="flex flex-wrap items-center gap-2">
					<span class="min-w-[8rem] flex-1 truncate text-base text-ink-gray-9">{{
						row.label
					}}</span>
					<select
						v-model="row.operator"
						class="field !w-36"
						:aria-label="`${row.label}: condition`"
						@change="fit(row)"
					>
						<option v-for="op in row.operators" :key="op" :value="op">
							{{ conditionLabel(row.kind, op) }}
						</option>
					</select>
					<div class="min-w-[10rem] flex-[1.3]">
						<select
							v-if="row.operator === 'within'"
							v-model="row.value"
							class="field"
							required
							:aria-label="`${row.label}: period`"
						>
							<option value="" disabled>Pick one</option>
							<option v-for="span in TIMESPANS" :key="span" :value="span">
								{{ span }}
							</option>
						</select>
						<select
							v-else-if="FIXED[row.kind]"
							v-model="row.value"
							class="field"
							:aria-label="`${row.label}: value`"
						>
							<option
								v-for="[value, label] in FIXED[row.kind]"
								:key="value"
								:value="value"
							>
								{{ label }}
							</option>
						</select>
						<DateField
							v-else-if="needsValue(row.operator) && isDate(row.kind)"
							v-model="row.value"
							:label="`${row.label}: date`"
						/>
						<p v-else-if="picks(row)" class="truncate text-base text-ink-gray-7">
							{{
								row.value.map((one) => nameOf(row, one)).join(", ") || "Pick below"
							}}
						</p>
						<input
							v-else-if="needsValue(row.operator)"
							v-model.trim="row.value"
							class="field"
							required
							:type="isNumber(row.kind) ? 'number' : 'text'"
							:step="isNumber(row.kind) ? 'any' : undefined"
							autocomplete="off"
							:aria-label="`${row.label}: value`"
						/>
					</div>
					<button
						type="button"
						class="tap grid size-9 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2"
						:aria-label="`Remove the ${row.label} filter`"
						@click="rows.splice(index, 1)"
					>
						<LucideX class="size-4" />
					</button>
				</div>
				<div v-if="picks(row)" class="rounded-field bg-surface-gray-1 p-2.5">
					<input
						v-if="(row.choices?.length || 0) > 12"
						v-model="row.text"
						type="search"
						class="field mb-2"
						:placeholder="`Search ${row.label.toLowerCase()}`"
						:aria-label="`Search ${row.label}`"
						autocomplete="off"
					/>
					<p v-if="!row.choices" class="p-1 text-sm text-ink-gray-6">Loading…</p>
					<div
						v-else
						class="flex max-h-44 flex-wrap gap-1.5 overflow-y-auto"
						role="group"
						:aria-label="`${row.label}: choices`"
					>
						<button
							v-for="option in offered(row)"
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
							{{ option.label }}
						</button>
						<p v-if="!offered(row).length" class="p-1 text-sm text-ink-gray-6">
							None of your records has this filled in.
						</p>
					</div>
				</div>
			</div>
			<p v-if="!rows.length && !failed" class="py-2 text-base text-ink-gray-6">
				No filters. Add one to narrow the report.
			</p>
			<button
				v-if="rows.length < MAX"
				type="button"
				class="tap flex items-center gap-1.5 self-start rounded-control px-2 py-1.5 text-sm font-medium text-brand-ink hover:bg-surface-gray-2"
				@click="picking = true"
			>
				<LucidePlus class="size-4" /> Add filter
			</button>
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
					>Apply</Button
				>
			</footer>
		</template>
	</BottomSheet>
</template>

<script setup>
// A report's filters: any field, a condition and a value on each row.
import { Button } from "frappe-ui";
import { ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import DateField from "@/components/DateField.vue";
import ReportFieldPicker from "@/components/ReportFieldPicker.vue";
import { errorText, get } from "@/utils/api";
import { needsValue } from "@/utils/pipelineView";
import { TIMESPANS, conditionLabel, describe, isDate, isNumber } from "@/utils/report";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	recipe: { type: Object, required: true },
	// shows the changed recipe; it throws when the server refuses it
	show: { type: Function, required: true },
});

const MAX = 20; // the server's limit (sales_one/report_recipe.py)
const id = "report-filters";
const FIXED = {
	check: [
		[1, "Yes"],
		[0, "No"],
	],
	docstatus: [
		[0, "Draft"],
		[1, "Submitted"],
		[2, "Cancelled"],
	],
};
const rows = ref([]);
const picking = ref(false);
const failed = ref("");
const busy = ref(false);
let key = 0;

const isList = (kind, value) => kind === "text" && Array.isArray(value);
const picks = (row) => row.kind === "pick" && ["is", "is not"].includes(row.operator);
const nameOf = (row, value) =>
	row.choices?.find((one) => one.value === value)?.label || (value === "me" ? "Me" : value);
// what is picked already is offered too, when none of the user's records has it now
function offered(row) {
	const names = new Set(row.choices.map((one) => one.value));
	const more = [...new Set([...(row.person ? ["me"] : []), ...row.value])]
		.filter((value) => !names.has(value))
		.map((value) => ({ value, label: nameOf(row, value) }));
	const text = (row.text || "").toLowerCase();
	return [...more, ...row.choices].filter((one) => one.label.toLowerCase().includes(text));
}
function toggle(row, value) {
	row.value = row.value.includes(value)
		? row.value.filter((one) => one !== value)
		: [...row.value, value];
}

async function loadChoices(row) {
	try {
		row.choices = await get("sales_one.api.reports.get_choices", {
			doctype: props.recipe.doctype,
			path: row.path,
		});
	} catch (e) {
		row.choices = [];
		failed.value = errorText(e, "The choices couldn't be loaded.");
	}
}
// the value in the form the condition takes; "is" to "is not" keeps what was picked
function fit(row) {
	if (picks(row)) {
		if (!Array.isArray(row.value)) row.value = [];
		if (!row.choices) loadChoices(row);
	} else if (FIXED[row.kind]) row.value ||= 0;
	else if (Array.isArray(row.value) || !needsValue(row.operator) || isDate(row.kind))
		row.value = "";
}

function add(field) {
	rows.value.push({
		key: ++key,
		path: field.value,
		label: field.label,
		kind: field.kind,
		person: field.person,
		operators: field.operators,
		operator: field.operators[0],
		value: "",
		choices: null,
		text: "",
	});
	fit(rows.value.at(-1));
	picking.value = false;
}

async function apply() {
	const empty = rows.value.find(
		(row) =>
			needsValue(row.operator) &&
			(row.value === "" || (Array.isArray(row.value) && !row.value.length))
	);
	failed.value = empty ? `Pick a value for ${empty.label}.` : "";
	if (empty) return;
	busy.value = true;
	try {
		const filters = rows.value.map((row) => [
			row.path,
			row.operator,
			!needsValue(row.operator)
				? null
				: row.several?.join(", ") === row.value && row.operator !== "contains"
				? row.several
				: row.value,
		]);
		await props.show({ ...props.recipe, filters });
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
	picking.value = false;
	const { doctype, filters } = props.recipe;
	try {
		const known = await describe(
			doctype,
			filters.map(([path]) => path)
		);
		rows.value = filters.map(([path, operator, saved]) => ({
			key: ++key,
			path,
			...known[path],
			operator,
			value: isList(known[path].kind, saved) ? saved.join(", ") : saved ?? "",
			// text that is one of several values: they stay so unless the words are changed
			several: isList(known[path].kind, saved) ? saved : null,
			choices: null,
			text: "",
		}));
		rows.value.filter(picks).forEach(loadChoices);
	} catch (e) {
		failed.value = errorText(e, "The filters couldn't be loaded. Close this and try again.");
	}
}
// at once too: the first report is made with this sheet already open
watch(open, start, { immediate: true });
</script>
