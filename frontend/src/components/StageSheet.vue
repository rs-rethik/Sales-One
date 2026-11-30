<template>
	<BottomSheet
		v-model="open"
		:title="
			giving ? `Give this ${kind} to` : lostStatus ? `Mark as ${lostStatus}` : `Move ${kind}`
		"
	>
		<!-- a regional manager or manager gives the record to someone on the team -->
		<div v-if="giving" class="flex max-h-[70vh] flex-col gap-2 overflow-y-auto px-5 pb-5 pt-1">
			<p v-if="people === null" class="py-4 text-base text-ink-gray-6" aria-busy="true">
				Loading your team…
			</p>
			<p v-else-if="!people.length" class="py-4 text-base text-ink-gray-6">
				Nobody to give it to yet: your team has no Sales One users.
			</p>
			<button
				v-for="person in people || []"
				:key="person.name"
				type="button"
				class="flex min-h-11 items-center gap-3 rounded-field px-3 py-2.5 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2 disabled:opacity-60"
				:disabled="Boolean(busy)"
				@click="give(person)"
			>
				<InitialsAvatar :name="person.full_name || person.name" size="sm" />
				<span class="flex-1 text-base text-ink-gray-9">{{
					person.full_name || person.name
				}}</span>
				<LucideLoaderCircle
					v-if="busy === person.name"
					class="size-4 shrink-0 animate-spin text-ink-gray-5"
				/>
			</button>
			<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
			<Button size="lg" class="btn-round" @click="giving = false">Back</Button>
		</div>

		<!-- a Lost status first asks why, the way CRM's own form does -->
		<div v-else-if="lostStatus" class="flex flex-col gap-4 px-5 pb-5 pt-1">
			<FormField label="Why was it lost?">
				<ChoicePills v-model="reason" :options="reasons" />
			</FormField>
			<FormField
				v-slot="{ id }"
				label="Note"
				:hint="reason === 'Other' ? 'Needed when the reason is Other.' : 'Optional.'"
			>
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
					<span class="flex-1 text-base text-ink-gray-9">{{ stage.name }}</span>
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
			<button
				v-if="canConvert"
				type="button"
				class="flex items-center gap-3 rounded-card bg-brand-soft px-4 py-3 text-left text-brand-ink hover:opacity-90 disabled:opacity-60"
				:disabled="Boolean(busy)"
				@click="convert"
			>
				<LucideHandshake class="size-5 shrink-0" />
				<span class="flex flex-1 flex-col">
					<span class="text-base font-medium">Convert to deal</span>
					<span class="text-sm opacity-80"
						>The contact, company and products move to a new deal.</span
					>
				</span>
			</button>
			<button
				v-if="canReassign"
				type="button"
				class="flex min-h-11 items-center gap-3 rounded-field border border-outline-gray-2 px-4 py-3 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2 disabled:opacity-60"
				:disabled="Boolean(busy)"
				@click="startGiving"
			>
				<LucideUserRoundPlus class="size-5 shrink-0 text-ink-gray-6" />
				<span class="flex flex-1 flex-col">
					<span class="text-base font-medium text-ink-gray-9">Give to someone else</span>
					<span class="text-sm text-ink-gray-6">{{
						owner ? `Now with ${owner}` : "Nobody has it yet"
					}}</span>
				</span>
			</button>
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
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import { errorText, get, post } from "@/utils/api";

// v-model: open. Emits "moved" after a status change and "convert" when Convert to deal is tapped.
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
	status: { type: String, default: "" },
	stages: { type: Array, required: true },
	reasons: { type: Array, default: () => [] },
	canConvert: { type: Boolean, default: false },
	// giving the record to someone else: Regional Managers and above
	canReassign: { type: Boolean, default: false },
	owner: { type: String, default: "" },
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
const giving = ref(false);
const people = ref(null);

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
	giving.value = false;
});

async function startGiving() {
	giving.value = true;
	error.value = "";
	if (people.value) return;
	try {
		people.value = await get("sales_one.api.pipeline.get_assignees");
	} catch (e) {
		people.value = [];
		error.value = errorText(e, "Your team couldn't be loaded. Try again.");
	}
}

async function give(person) {
	busy.value = person.name;
	error.value = "";
	try {
		await post("sales_one.api.pipeline.reassign", {
			doctype: props.doctype,
			name: props.name,
			user: person.name,
		});
		toast.success(`Given to ${person.full_name || person.name}`);
		open.value = false;
		emit("moved", props.status);
	} catch (e) {
		error.value = errorText(e, "It couldn't be given to them. Try again.");
	} finally {
		busy.value = "";
	}
}

function pick(stage) {
	error.value = "";
	if (stage.name === props.status) open.value = false;
	else if (stage.type === "Lost") lostStatus.value = stage.name;
	else move(stage.name);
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

// The page converts: through the customer wizard when there is one, else CRM's plain conversion.
function convert() {
	open.value = false;
	emit("convert");
}
</script>
