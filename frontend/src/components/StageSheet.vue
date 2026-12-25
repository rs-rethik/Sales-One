<template>
	<BottomSheet
		v-model="open"
		:title="lostStatus ? `Mark as ${lostStatus}` : `Change ${kind} status`"
	>
		<!-- a Lost status first asks why, the way CRM's own form does -->
		<div v-if="lostStatus" class="flex flex-col gap-4 px-5 pb-5 pt-1">
			<FormField label="Why was it lost?">
				<ChoicePills v-model="reason" :options="reasons" />
			</FormField>
			<FormField v-slot="{ id }" label="Note">
				<textarea
					:id="id"
					v-model="notes"
					rows="3"
					class="field !h-auto py-2.5"
					placeholder="Went with a mill in Erode at ₹4 less a kg"
				/>
			</FormField>
			<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
			<div class="flex gap-2">
				<Button size="lg" class="flex-1 btn-round" @click="lostStatus = ''">Back</Button>
				<Button
					variant="solid"
					theme="red"
					size="lg"
					class="flex-1 btn-round"
					:loading="busy === lostStatus"
					:disabled="!reason || (reason === 'Other' && !notes.trim())"
					@click="move(lostStatus)"
				>
					Mark as {{ lostStatus }}
				</Button>
			</div>
		</div>

		<div v-else class="flex max-h-[70vh] flex-col gap-4 overflow-y-auto px-5 pb-5 pt-1">
			<section v-for="group in groups" :key="group.label" class="flex flex-col gap-1">
				<h3 class="text-xs font-semibold uppercase tracking-wide text-ink-gray-5">
					{{ group.label }}
				</h3>
				<button
					v-for="stage in group.stages"
					:key="stage.name"
					type="button"
					class="flex min-h-11 items-center gap-3 rounded-field px-3 py-2.5 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2 disabled:opacity-60"
					:aria-current="stage.name === status ? 'true' : undefined"
					:disabled="Boolean(busy)"
					@click="pick(stage)"
				>
					<span class="size-2.5 shrink-0 rounded-full" :class="dot[group.label]" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-base text-ink-gray-9">{{ stage.name }}</span>
						<span v-if="makesDeal(stage)" class="text-sm text-ink-gray-6"
							>Makes it a deal</span
						>
					</span>
					<LucideLoaderCircle
						v-if="busy === stage.name"
						class="size-4 shrink-0 animate-spin text-ink-gray-5"
					/>
					<LucideCheck
						v-else-if="stage.name === status"
						class="size-5 shrink-0 text-brand-ink"
					/>
				</button>
			</section>
			<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
		</div>
	</BottomSheet>
</template>

<script setup>
import { Button } from "frappe-ui";
import { toast } from "@/utils/toast";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import FormField from "@/components/FormField.vue";
import { errorText, post } from "@/utils/api";
import { convertsLead } from "@/utils/convert";

// v-model: open. Emits "moved" after a status change, and "convert" with the status when a lead not yet
// made a deal is moved to a Won status: the page then makes the deal (utils/convert.js).
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
	status: { type: String, default: "" },
	stages: { type: Array, required: true },
	reasons: { type: Array, default: () => [] },
	// a lead not yet made a deal
	hasDeal: { type: Boolean, default: false },
	// the user may make the deal: CRM takes it only from the lead's owner or an assignee
	canConvert: { type: Boolean, default: false },
});
const emit = defineEmits(["moved", "convert"]);

const GROUPS = [
	{ label: "In progress", types: ["Open", "Ongoing"] },
	{ label: "On hold", types: ["On Hold"] },
	{ label: "Won", types: ["Won"] },
	{ label: "Lost", types: ["Lost"] },
];
const dot = {
	"In progress": "bg-surface-blue-3",
	"On hold": "bg-surface-amber-3",
	Won: "bg-surface-green-3",
	Lost: "bg-surface-red-3",
};
const kind = props.doctype === "CRM Deal" ? "deal" : "lead";
const busy = ref("");
const error = ref("");
const lostStatus = ref("");
const reason = ref("");
const notes = ref("");

const groups = computed(() =>
	GROUPS.map((group) => ({
		label: group.label,
		stages: props.stages.filter((s) => group.types.includes(s.type)),
	})).filter((group) => group.stages.length)
);

watch(open, (value) => {
	if (!value) return;
	error.value = "";
	lostStatus.value = "";
	reason.value = "";
	notes.value = "";
});

function pick(stage) {
	error.value = "";
	if (stage.name === props.status) open.value = false;
	else if (stage.type === "Lost") lostStatus.value = stage.name;
	else if (makesDeal(stage)) convert(stage.name);
	else move(stage.name);
}

function makesDeal(stage) {
	return convertsLead(props.doctype, stage.type, props.hasDeal);
}

async function move(status) {
	busy.value = status;
	error.value = "";
	try {
		await post("sales_one.api.pipeline.move_stage", {
			doctype: props.doctype,
			name: props.name,
			status,
			lost_reason: lostStatus.value ? reason.value : undefined,
			lost_notes: lostStatus.value ? notes.value : undefined,
		});
		toast.success(`Moved to ${status}`);
		open.value = false;
		emit("moved", status);
	} catch (e) {
		error.value = errorText(e, "The status couldn't be changed. Try again.");
	} finally {
		busy.value = "";
	}
}

function convert(status) {
	if (!props.canConvert) {
		error.value = `Only the lead's owner or someone assigned to it can make it a deal.`;
		return;
	}
	open.value = false;
	emit("convert", status);
}
</script>
