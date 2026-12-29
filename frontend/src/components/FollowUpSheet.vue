<template>
	<BottomSheet v-model="open" :title="title" :subtitle="subtitle">
		<form class="flex flex-col gap-4 px-5 pb-5 pt-1" @submit.prevent="save">
			<FormField v-slot="{ id }" label="What to do">
				<input
					:id="id"
					v-model="what"
					type="text"
					class="field"
					placeholder="Call to confirm the quantity"
				/>
			</FormField>
			<FormField v-slot="{ id }" label="When">
				<DateField :id="id" v-model="date" :min="today" label="When" />
			</FormField>
			<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
			<div class="flex justify-end gap-2">
				<Button type="button" @click="open = false">Later</Button>
				<Button
					type="submit"
					variant="solid"
					:loading="saving"
					:disabled="!what.trim() || !date"
				>
					Save follow-up
				</Button>
			</div>
		</form>
	</BottomSheet>
</template>

<script setup>
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { ref, watch } from "vue";
import DateField from "@/components/DateField.vue";
import BottomSheet from "@/components/BottomSheet.vue";
import FormField from "@/components/FormField.vue";
import { errorText, post } from "@/utils/api";

// v-model: open. A follow-up for one lead or deal, asked right after a lead became a deal (Record.vue).
// Emits "saved" once the task is made.
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
	title: { type: String, default: "Add a follow-up" },
	subtitle: { type: String, default: "" },
});
const emit = defineEmits(["saved"]);
const today = dayjs().format("YYYY-MM-DD");

const what = ref("");
const date = ref("");
const saving = ref(false);
const error = ref("");

// fresh each time it opens; it may be shown open from the start (Record.vue after a conversion)
watch(
	open,
	(value) => {
		if (!value) return;
		what.value = "";
		date.value = dayjs().add(1, "day").format("YYYY-MM-DD");
		error.value = "";
	},
	{ immediate: true }
);

async function save() {
	saving.value = true;
	error.value = "";
	try {
		await post("sales_one.api.create.create_follow_up", {
			values: {
				title: what.value,
				due_date: date.value,
				reference_doctype: props.doctype,
				reference_docname: props.name,
			},
		});
		open.value = false;
		emit("saved");
	} catch (e) {
		error.value = errorText(e, "The follow-up couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}
</script>
