<template>
	<section class="panel flex flex-col gap-4 p-4">
		<div class="flex items-start gap-3">
			<span
				class="grid size-10 shrink-0 place-items-center rounded-full"
				:class="
					flow.waiting.length
						? 'bg-surface-amber-2 text-ink-amber-8'
						: cancelled
						? 'bg-surface-red-2 text-ink-red-7'
						: 'bg-surface-green-2 text-ink-green-7'
				"
				aria-hidden="true"
			>
				<LucideHourglass v-if="flow.waiting.length" class="size-[18px]" />
				<LucideX v-else-if="cancelled" class="size-[18px]" />
				<LucideCheck v-else class="size-[18px]" />
			</span>
			<div class="flex min-w-0 flex-1 flex-col gap-0.5">
				<h2 class="text-base font-semibold text-ink-gray-9">
					{{ cancelled ? "Cancelled" : flow.state }}
				</h2>
				<p v-if="flow.waiting.length" class="text-sm text-ink-gray-7">
					Waiting for
					<span class="font-medium text-ink-gray-9">{{ either(flow.waiting) }}</span>
					<span class="text-ink-gray-5"> · since {{ day(flow.since) }}</span>
				</p>
				<p v-else-if="!cancelled" class="text-sm text-ink-gray-6">
					No approval is pending.
				</p>
			</div>
		</div>
		<div v-if="flow.actions.length" class="flex flex-wrap gap-2">
			<Button
				v-for="step in flow.actions"
				:key="step.action"
				size="lg"
				class="btn-lg"
				:variant="step.kind === 'rejected' || step.reasons ? 'subtle' : 'solid'"
				:theme="step.kind === 'rejected' || step.cancels ? 'red' : 'gray'"
				@click="start(step)"
			>
				{{ step.action }}
			</Button>
		</div>
	</section>

	<BottomSheet v-model="open" :title="picked?.action || ''" :subtitle="name">
		<form v-if="picked" class="flex flex-col gap-4 px-5 pb-5 pt-1" @submit.prevent="take">
			<p class="text-base text-ink-gray-8">{{ effect }}</p>
			<FormField v-if="picked.reasons" v-slot="{ id }" label="Reason">
				<SelectField
					:id="id"
					v-model="reason"
					:options="picked.reasons"
					label="Reason"
					placeholder="Pick a reason"
				/>
			</FormField>
			<FormField v-slot="{ id }" :label="noteLabel">
				<textarea
					:id="id"
					v-model="note"
					rows="3"
					class="field h-auto py-2"
					:placeholder="
						picked.kind === 'rejected' ? 'What has to change' : 'Shown in the activity'
					"
				/>
			</FormField>
			<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
			<div class="flex justify-end gap-2">
				<Button type="button" size="lg" class="btn-lg" @click="open = false">Back</Button>
				<Button
					type="submit"
					variant="solid"
					size="lg"
					class="btn-lg"
					:theme="picked.kind === 'rejected' || picked.cancels ? 'red' : 'gray'"
					:loading="saving"
					:disabled="!ready"
				>
					{{ picked.action }}
				</Button>
			</div>
		</form>
	</BottomSheet>
</template>

<script setup>
// Where a sales order stands in its workflow, whose turn it is, and the steps the user may take
// (sales_one/order_flow.py). Emits "moved" once a step is taken.
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, ref } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import FormField from "@/components/FormField.vue";
import SelectField from "@/components/SelectField.vue";
import { errorText, post } from "@/utils/api";
import { toast } from "@/utils/toast";

const props = defineProps({
	name: { type: String, required: true },
	flow: { type: Object, required: true },
	cancelled: { type: Boolean, default: false },
});
const emit = defineEmits(["moved"]);

const open = ref(false);
const picked = ref(null);
const note = ref("");
const reason = ref("");
const saving = ref(false);
const error = ref("");

const day = (time) => dayjs(time).format("D MMM YYYY");
const either = (roles) => roles.join(" or ");

const effect = computed(() => {
	const step = picked.value;
	if (step.cancels) return "This cancels the order. It can't be undone.";
	const moves = `The order ${step.kind === "rejected" ? "goes back" : "moves"} to “${
		step.next_state
	}”`;
	const then = step.next_roles.length ? ` and waits for ${either(step.next_roles)}.` : ".";
	return `${moves}${then}${step.submits ? " It can't be edited here after that." : ""}`;
});
const needsNote = computed(() => Boolean(picked.value.reasons) && reason.value === "Other");
const noteLabel = computed(() => {
	if (needsNote.value) return "Remarks";
	if (picked.value.reasons) return "Remarks (optional)";
	return picked.value.kind === "rejected" ? "Reason (optional)" : "Note (optional)";
});
const ready = computed(
	() =>
		(!picked.value.reasons || reason.value) && (!needsNote.value || Boolean(note.value.trim()))
);

function start(step) {
	picked.value = step;
	note.value = "";
	reason.value = "";
	error.value = "";
	open.value = true;
}

async function take() {
	if (saving.value || !ready.value) return;
	saving.value = true;
	error.value = "";
	try {
		await post("sales_one.api.create.take_order_step", {
			name: props.name,
			action: picked.value.action,
			state: props.flow.state,
			note: note.value.trim(),
			reason: reason.value,
		});
		open.value = false;
		toast.success(`Now ${picked.value.next_state}`);
		emit("moved");
	} catch (e) {
		error.value = errorText(e, "That step couldn't be taken. Try again.");
	} finally {
		saving.value = false;
	}
}
</script>
