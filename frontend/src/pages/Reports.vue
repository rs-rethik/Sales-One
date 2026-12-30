<template>
	<PageBody title="Reports" subtitle="Build a table, save it, export it" width="full" hero>
		<template #actions>
			<Button size="lg" class="btn-lg" @click="startNew">
				<template #prefix><LucidePlus class="size-4" /></template>
				New report
			</Button>
		</template>

		<div class="flex flex-col gap-4">
			<!-- asked for in words: Jarvis writes the report's recipe, Sales One reads the data -->
			<section v-if="boot.has_report_ai" class="panel flex flex-col" aria-label="Ask Jarvis">
				<h2
					class="flex items-center gap-1.5 px-4 py-3 text-base font-semibold text-ink-gray-9"
				>
					<LucideSparkles class="size-4 text-brand" aria-hidden="true" /> Ask Jarvis for
					a report
				</h2>
				<div class="flex max-h-[30vh] flex-col gap-2.5 overflow-y-auto px-4">
					<template v-for="(turn, index) in chat.turns" :key="index">
						<p
							v-if="turn.kind === 'question'"
							class="max-w-[90%] self-end rounded-card rounded-br-sm bg-surface-gray-2 px-3 py-2 text-base text-ink-gray-9"
						>
							{{ turn.text }}
						</p>
						<div
							v-else
							class="max-w-[95%] self-start text-base text-ink-gray-8"
							:role="turn.kind === 'error' ? 'alert' : undefined"
							:aria-busy="turn.kind === 'jarvis' && !turn.done"
						>
							<p class="whitespace-pre-line break-words">{{ turn.text }}</p>
							<p
								v-if="turn.kind === 'jarvis' && !turn.done"
								class="animate-pulse text-sm text-ink-gray-6"
							>
								{{ turn.status }}
							</p>
						</div>
					</template>
					<div ref="end" />
				</div>
				<form
					class="flex items-end gap-2 px-4 pb-3"
					:class="chat.turns.length && 'pt-3'"
					@submit.prevent="ask"
				>
					<textarea
						v-model="question"
						rows="2"
						maxlength="500"
						class="field min-w-0 flex-1 resize-none py-2"
						:placeholder="
							listening
								? 'Listening…'
								: report
								? 'Change this report or ask for another, e.g. only Tiruppur'
								: 'Type what the report should show'
						"
						aria-label="What the report should show"
						@keydown.enter.exact.prevent="ask"
					/>
					<button
						v-if="canListen"
						type="button"
						class="grid size-9 shrink-0 place-items-center rounded-full"
						:class="
							listening
								? 'bg-surface-red-2 text-ink-red-6'
								: 'text-brand hover:bg-surface-gray-2'
						"
						:aria-label="listening ? 'Stop listening' : 'Ask by voice'"
						:aria-pressed="listening"
						@click="toggleVoice"
					>
						<LucideMic class="size-5" />
					</button>
					<Button
						variant="solid"
						size="lg"
						class="btn-round shrink-0"
						type="submit"
						aria-label="Ask"
						:disabled="!question.trim() || chat.busy"
					>
						<template #icon><LucideArrowUp class="size-5" /></template>
					</Button>
				</form>
				<p v-if="voiceError" role="alert" class="px-4 pb-3 text-sm text-ink-gray-7">
					{{ voiceError }}
				</p>
				<div v-if="!chat.turns.length" class="flex flex-wrap gap-1.5 px-4 pb-4">
					<button
						v-for="example in EXAMPLES"
						:key="example"
						type="button"
						class="tap min-h-9 rounded-full border border-outline-gray-2 bg-surface-base px-3 py-1 text-left text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2"
						:disabled="chat.busy"
						@click="ask(example)"
					>
						{{ example }}
					</button>
				</div>
			</section>
			<p v-else class="rounded-field bg-surface-gray-1 px-3 py-2 text-base text-ink-gray-7">
				Asking Jarvis for a report isn't on for your login. Ask your admin for the Jarvis
				User role. You can still build a report yourself with New report.
			</p>

			<div class="flex min-w-0 flex-1 flex-col gap-3">
				<div class="flex flex-wrap items-center gap-2">
					<SelectField
						v-if="saved.length"
						:model-value="state.name"
						class="!w-64"
						label="My reports"
						placeholder="My reports"
						:options="saved.map((one) => ({ value: one.name, label: one.title }))"
						@update:model-value="openSaved"
					/>
					<template v-if="report">
						<Button size="lg" class="btn-lg" @click="sheet = 'columns'">
							<template #prefix><LucideColumns3 class="size-4" /></template>
							Columns
						</Button>
						<Button size="lg" class="btn-lg" @click="sheet = 'filters'">
							<template #prefix><LucideListFilter class="size-4" /></template>
							Filters{{ filterCount ? ` (${filterCount})` : "" }}
						</Button>
						<Button size="lg" class="btn-lg" @click="startSave">
							<template #prefix><LucideSave class="size-4" /></template>
							{{ state.name && state.changed ? "Save changes" : "Save" }}
						</Button>
						<Button
							variant="solid"
							size="lg"
							class="btn-lg"
							:loading="exporting"
							:disabled="!report.count"
							@click="exportExcel"
						>
							<template #prefix><LucideDownload class="size-4" /></template>
							Export Excel
						</Button>
						<Button
							v-if="state.name"
							size="lg"
							class="btn-lg"
							aria-label="Delete this report"
							title="Delete this report"
							@click="sheet = 'delete'"
						>
							<template #icon><LucideTrash2 class="size-4" /></template>
						</Button>
					</template>
				</div>

				<p
					v-if="error"
					role="alert"
					class="rounded-field bg-surface-amber-1 px-3 py-2 text-base text-ink-gray-8"
				>
					{{ error }}
				</p>
				<SkeletonRows v-if="loading && !report" />
				<template v-else-if="report">
					<div class="flex flex-col gap-0.5" :class="loading && 'opacity-60'">
						<h2 class="text-lg font-semibold text-ink-gray-9">
							{{ report.recipe.title }}
						</h2>
						<p v-if="report.notes.length" class="text-sm text-ink-gray-6">
							{{ report.notes.join(" ") }}
						</p>
					</div>
					<DataTable
						:columns="columns"
						:rows="report.rows"
						:count="report.count"
						noun="rows"
						:totals="totals"
						:sort="sortField"
						:descending="report.recipe.sort?.descending ?? true"
						:size="state.size"
						:busy="adding"
						:opens="(row) => !!recordRoute(row)"
						@open="(row) => router.push(recordRoute(row))"
						@sort="sortBy"
						@size="resize"
						@more="more"
					>
						<template #empty>Nothing matches. Change the filters.</template>
					</DataTable>
				</template>
				<div
					v-else-if="!error"
					class="panel flex flex-col items-start gap-3 p-5 text-base text-ink-gray-7"
				>
					<p>
						{{
							boot.has_report_ai
								? "Ask Jarvis for a report, or build one yourself."
								: "Pick what to report on, then its columns, filters and totals."
						}}
					</p>
					<Button variant="solid" size="lg" class="btn-lg" @click="startNew"
						>Build a report</Button
					>
				</div>
			</div>
		</div>

		<BottomSheet
			:model-value="sheet === 'new'"
			title="New report"
			subtitle="What is it about?"
			@update:model-value="closeSheet"
		>
			<div class="flex flex-col gap-3 px-5 pb-5 pt-2">
				<input
					v-model="find"
					type="search"
					class="field"
					placeholder="Search, e.g. sales order"
					aria-label="Search what to report on"
					autocomplete="off"
				/>
				<p v-if="!doctypes.length" class="py-2 text-base text-ink-gray-6">
					{{ doctypesError || "Loading…" }}
				</p>
				<ul class="flex flex-col">
					<li
						v-for="one in foundDoctypes"
						:key="one.value"
						class="border-t border-outline-gray-1 first:border-t-0"
					>
						<button
							type="button"
							class="w-full px-2 py-2.5 text-left text-base text-ink-gray-9 hover:bg-surface-gray-1"
							@click="begin(one)"
						>
							{{ one.label }}
						</button>
					</li>
				</ul>
			</div>
		</BottomSheet>

		<ReportColumns
			v-if="editing"
			:model-value="sheet === 'columns'"
			:recipe="editing"
			:show="change"
			@update:model-value="closeSheet"
		/>
		<ReportFilters
			v-if="editing"
			:model-value="sheet === 'filters'"
			:recipe="editing"
			:show="change"
			@update:model-value="closeSheet"
		/>

		<BottomSheet
			:model-value="sheet === 'save'"
			title="Save report"
			subtitle="Only you see it. It opens with fresh figures."
			@update:model-value="closeSheet"
		>
			<form class="flex flex-col gap-3 px-5 pb-5 pt-2" @submit.prevent="save(false)">
				<p v-if="saveError" role="alert" class="text-base text-ink-red-7">
					{{ saveError }}
				</p>
				<input
					v-model.trim="title"
					class="field"
					maxlength="140"
					required
					placeholder="Name"
					aria-label="Name of the report"
				/>
				<div class="flex justify-end gap-2">
					<Button
						v-if="state.name"
						size="lg"
						class="btn-lg"
						type="button"
						:disabled="!title || saving"
						@click="save(true)"
						>Save as a copy</Button
					>
					<Button
						variant="solid"
						size="lg"
						class="btn-lg"
						type="submit"
						:loading="saving"
						>Save</Button
					>
				</div>
			</form>
		</BottomSheet>

		<BottomSheet
			:model-value="sheet === 'delete'"
			title="Delete this report?"
			@update:model-value="closeSheet"
		>
			<div class="flex flex-col gap-4 px-5 pb-5 pt-2">
				<p class="text-base text-ink-gray-7">
					“{{ savedTitle }}” is removed from your reports. The records in it stay.
				</p>
				<div class="flex justify-end gap-2">
					<Button size="lg" class="btn-lg" @click="closeSheet">Keep it</Button>
					<Button
						variant="solid"
						theme="red"
						size="lg"
						class="btn-lg"
						:loading="saving"
						@click="remove"
						>Delete</Button
					>
				</div>
			</div>
		</BottomSheet>
	</PageBody>
</template>

<script>
import { reactive } from "vue";
import { newChat } from "@/utils/jarvisChat";

// The report on the screen and the conversation about it stay while the user looks at another page.
// name: the saved report it is, if any; changed: since it was saved; problem: why Jarvis's last one failed
// size: the rows at a time
const state = reactive({ report: null, name: "", changed: false, problem: "", size: 100 });
const chat = newChat();
</script>

<script setup>
// Reports: a table of any records the user may read, asked for in words (Jarvis) or built by hand, then
// saved and exported. The recipe is checked and run by the server (sales_one/report_recipe.py).
import { Button } from "frappe-ui";
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import BottomSheet from "@/components/BottomSheet.vue";
import DataTable from "@/components/DataTable.vue";
import PageBody from "@/components/PageBody.vue";
import ReportColumns from "@/components/ReportColumns.vue";
import ReportFilters from "@/components/ReportFilters.vue";
import SelectField from "@/components/SelectField.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import { boot } from "@/boot";
import { errorText, get, post } from "@/utils/api";
import { useJarvisChat } from "@/utils/jarvisChat";
import { cellText, downloadExcel, isDate, isNumber, runReport } from "@/utils/report";
import { toast } from "@/utils/toast";
import { canListen, useVoice } from "@/utils/voice";

const router = useRouter();
const report = computed(() => state.report);
const loading = ref(false);
const error = ref("");
// which sheet is open: new, columns, filters, save, delete
const sheet = ref("");
const closeSheet = () => (sheet.value = "");

// --- the report on the screen -------------------------------------------------------------------

let latest = 0;
// Runs a recipe and shows it. It throws when the server refuses: the report before it stays.
async function show(recipe, name = "") {
	const ticket = ++latest;
	loading.value = true;
	try {
		const answer = await runReport(recipe, 0, state.size);
		if (ticket !== latest) return;
		error.value = "";
		Object.assign(state, { report: answer, name, changed: false, problem: "" });
	} finally {
		if (ticket === latest) loading.value = false;
	}
}
async function change(recipe) {
	// still the saved report, unless it is now about something else
	const same = !draft.value && recipe.doctype === state.report?.recipe.doctype;
	await show(recipe, same ? state.name : "");
	state.changed = Boolean(state.name);
	// a new report by hand is not what the conversation was about
	if (draft.value) clear();
	draft.value = null;
}

const TEXT = ["text", "pick"];
const columns = computed(() => {
	const first = report.value.columns.findIndex((column) => TEXT.includes(column.kind));
	return report.value.columns.map((column, index) => ({
		field: column.field,
		label: column.label,
		right: isNumber(column.kind),
		strong: index === first,
		share: !TEXT.includes(column.kind) ? undefined : index === first ? "main" : "name",
		text: (row) => cellText(row[column.field], column.kind),
	}));
});
const totals = computed(() => {
	const kinds = Object.fromEntries(report.value.columns.map((c) => [c.field, c.kind]));
	const found = Object.entries(report.value.totals).filter(([, value]) => value !== null);
	if (!found.length) return null;
	return Object.fromEntries(
		found.map(([field, value]) => [field, cellText(value, kinds[field])])
	);
});
const filterCount = computed(() => report.value.recipe.filters.length);
const sortField = computed(() => {
	const { sort } = report.value.recipe;
	return sort ? `c${sort.column}` : "";
});

async function sortBy(field) {
	const { recipe, columns: shown } = report.value;
	const kind = shown.find((column) => column.field === field).kind;
	// a second tap turns it round; a new column starts with the biggest, the latest, or A
	const descending =
		sortField.value === field ? !recipe.sort.descending : isNumber(kind) || isDate(kind);
	try {
		await change({ ...recipe, sort: { column: Number(field.slice(1)), descending } });
	} catch (e) {
		error.value = errorText(e, "The report couldn't be sorted. Try again.");
	}
}

// 20, 100, 500 or 2500 rows at a time, from the first again
async function resize(size) {
	const { name, changed, problem } = state;
	state.size = size;
	try {
		await show(report.value.recipe, name);
		Object.assign(state, { changed, problem });
	} catch (e) {
		error.value = errorText(e, "The report couldn't be read. Try again.");
	}
}

const adding = ref(false);
async function more() {
	const now = state.report;
	adding.value = true;
	try {
		const next = await runReport(now.recipe, now.rows.length, state.size);
		// another report was asked for meanwhile
		if (state.report !== now) return;
		now.rows.push(...next.rows);
		now.count = next.rows.length ? next.count : now.rows.length;
	} catch (e) {
		toast.error("More couldn't be loaded", errorText(e, "Try again."));
	} finally {
		adding.value = false;
	}
}

// the records that have a page of their own in the app
const PAGES = {
	"CRM Deal": "Deal",
	"CRM Lead": "Lead",
	Quotation: "Quotation",
	"Sales Order": "Order",
	Customer: "Customer",
};
function recordRoute(row) {
	const name = PAGES[report.value.recipe.doctype];
	return name && row.record ? { name, params: { name: row.record } } : null;
}

const exporting = ref(false);
async function exportExcel() {
	exporting.value = true;
	try {
		await downloadExcel(report.value.recipe);
	} catch (e) {
		toast.error("The report couldn't be exported", errorText(e, "Try again."));
	} finally {
		exporting.value = false;
	}
}

// --- built by hand ------------------------------------------------------------------------------

const doctypes = ref([]);
const doctypesError = ref("");
const find = ref("");
const foundDoctypes = computed(() => {
	const words = find.value.toLowerCase().trim();
	return doctypes.value.filter((one) => one.label.toLowerCase().includes(words)).slice(0, 60);
});
// a new report until its first columns are picked
const draft = ref(null);
const editing = computed(() => draft.value || report.value?.recipe);
watch(sheet, (value) => value !== "columns" && (draft.value = null));

async function startNew() {
	sheet.value = "new";
	find.value = "";
	if (doctypes.value.length) return;
	doctypesError.value = "";
	try {
		doctypes.value = await get("sales_one.api.reports.get_doctypes");
	} catch (e) {
		doctypesError.value = errorText(e, "The list couldn't be loaded. Try again.");
	}
}
function begin({ value, label }) {
	draft.value = { title: label, doctype: value, columns: [], filters: [], sort: null };
	sheet.value = "columns";
}

// --- saved --------------------------------------------------------------------------------------

const saved = ref([]);
const savedTitle = computed(() => saved.value.find((one) => one.name === state.name)?.title);
async function loadSaved() {
	try {
		saved.value = await get("sales_one.api.reports.get_reports");
	} catch (e) {
		error.value = errorText(e, "Your reports couldn't be loaded. Reload the page.");
	}
}
onMounted(loadSaved);

async function openSaved(name) {
	if (!name) return;
	try {
		await show(await get("sales_one.api.reports.get_saved", { name }), name);
		clear();
	} catch (e) {
		error.value = errorText(e, "This report couldn't be opened. Try again.");
	}
}

const title = ref("");
const saving = ref(false);
const saveError = ref("");
function startSave() {
	title.value = savedTitle.value || report.value.recipe.title;
	saveError.value = "";
	sheet.value = "save";
}
async function save(copy) {
	saving.value = true;
	saveError.value = "";
	try {
		const kept = await post("sales_one.api.reports.save", {
			recipe: report.value.recipe,
			title: title.value,
			name: copy ? undefined : state.name || undefined,
		});
		state.report.recipe = kept.recipe;
		Object.assign(state, { name: kept.name, changed: false });
		closeSheet();
		toast.success("Report saved");
		await loadSaved();
	} catch (e) {
		saveError.value = errorText(e, "The report couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}
async function remove() {
	saving.value = true;
	try {
		await post("sales_one.api.reports.delete", { name: state.name });
		Object.assign(state, { report: null, name: "", changed: false });
		closeSheet();
		toast.success("Report deleted");
		await loadSaved();
	} catch (e) {
		toast.error("The report couldn't be deleted", errorText(e, "Try again."));
	} finally {
		saving.value = false;
	}
}

// --- asked of Jarvis ----------------------------------------------------------------------------

const EXAMPLES = [
	"Sales orders this quarter by customer, with kg and value",
	"My open deals by stage, with value",
	"Quotations this month, biggest first",
];
const question = ref("");
const { end, send, clear } = useJarvisChat(chat, {
	ask: (words) =>
		post("sales_one.api.reports.ask", {
			question: words,
			conversation: chat.conversation || undefined,
			recipe: state.report?.recipe,
			problem: state.problem || undefined,
		}),
	read: (message) =>
		get("sales_one.api.reports.get_answer", { conversation: chat.conversation, message }),
	async finish(reply, turn) {
		if (reply.problem) return refused(turn, reply.problem);
		if (!reply.recipe) {
			turn.text ||= "Jarvis gave no answer. Try asking again.";
			return;
		}
		turn.text ||= "Here is the report.";
		try {
			await change(reply.recipe);
		} catch (e) {
			refused(turn, errorText(e, "The report couldn't be shown."));
		}
	},
});
// Jarvis is told why with the next question
function refused(turn, reason) {
	state.problem = reason;
	turn.text = `This report can't be shown: ${reason} Ask in another way.`;
}
function ask(example) {
	// the form and the Enter key pass their event
	const words = (typeof example === "string" ? example : question.value).trim();
	if (!words || chat.busy) return;
	question.value = "";
	send(words);
}

const {
	listening,
	error: voiceError,
	toggle,
} = useVoice((words) => {
	question.value = words;
});
function toggleVoice() {
	if (!listening.value) question.value = "";
	toggle();
}
</script>
