<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			:title="spec.title"
			:subtitle="party ? `For ${party.title}` : spec.subtitle"
			back="Back"
			width="sm"
		>
			<!-- receipt: money a customer paid -->
			<template v-if="kind === 'receipt'">
				<FormField v-slot="{ id }" label="Customer">
					<CustomerPicker :id="id" v-model="party" />
				</FormField>
				<FormField v-slot="{ id }" label="Amount (₹)">
					<input
						:id="id"
						v-model="amount"
						type="number"
						min="0"
						inputmode="decimal"
						class="field tabular-nums"
						placeholder="0"
					/>
				</FormField>
				<FormField label="Paid by">
					<ChoicePills v-model="mode" :options="['Cheque', 'NEFT', 'Cash']" />
				</FormField>
				<FormField
					v-slot="{ id }"
					:label="mode === 'Cheque' ? 'Cheque number' : 'Reference'"
				>
					<input
						:id="id"
						v-model="reference"
						type="text"
						class="field"
						:placeholder="mode === 'Cheque' ? '000123' : 'UTR or note'"
					/>
				</FormField>
				<FormField
					label="Photo of the cheque or slip"
					hint="Photos are added when saving arrives."
				>
					<div
						class="grid h-20 place-items-center rounded-field border border-dashed border-outline-gray-3 text-ink-gray-5"
					>
						<LucideCamera class="size-6" />
					</div>
				</FormField>
			</template>

			<!-- follow-up: a CRM task with a date -->
			<template v-else-if="kind === 'follow-up'">
				<FormField v-slot="{ id }" label="What to do">
					<input
						:id="id"
						v-model="title"
						type="text"
						class="field"
						placeholder="Call back about the 40s price"
					/>
				</FormField>
				<FormField v-slot="{ id }" label="When">
					<input :id="id" v-model="date" type="date" :min="today" class="field" />
				</FormField>
				<FormField v-slot="{ id }" label="For">
					<RecordPicker :id="id" v-model="party" />
				</FormField>
			</template>

			<!-- expense: a bill to claim -->
			<template v-else>
				<p
					v-if="formOptions.loaded && !formOptions.has_employee"
					role="alert"
					class="rounded-card bg-surface-amber-1 px-4 py-3 text-base text-ink-amber-8"
				>
					Your user isn't linked to an Employee in HR yet, so claims can't be saved. Ask
					HR to link it.
				</p>
				<FormField label="Type">
					<ChoicePills v-model="expenseType" :options="formOptions.expense_types" />
				</FormField>
				<FormField v-slot="{ id }" label="Amount (₹)">
					<input
						:id="id"
						v-model="amount"
						type="number"
						min="0"
						inputmode="decimal"
						class="field tabular-nums"
						placeholder="0"
					/>
				</FormField>
				<FormField v-slot="{ id }" label="Bill date">
					<input :id="id" v-model="date" type="date" :max="today" class="field" />
				</FormField>
				<FormField v-slot="{ id }" label="What it was for">
					<input
						:id="id"
						v-model="description"
						type="text"
						class="field"
						placeholder="Lunch with the buyer at KPR Knits"
					/>
				</FormField>
				<FormField label="Bill photo">
					<label
						class="relative grid h-28 cursor-pointer place-items-center overflow-hidden rounded-field border border-dashed border-outline-gray-3 text-ink-gray-5 hover:bg-surface-gray-1 active:bg-surface-gray-2"
					>
						<img
							v-if="photoPreview"
							:src="photoPreview"
							alt="The bill"
							class="absolute inset-0 size-full object-cover"
						/>
						<span v-else class="flex flex-col items-center gap-1 text-sm">
							<LucideCamera class="size-7" />
							{{ uploading ? "Adding the photo…" : "Snap or pick the bill" }}
						</span>
						<input
							type="file"
							accept="image/*"
							capture="environment"
							class="sr-only"
							@change="addPhoto"
						/>
					</label>
				</FormField>
			</template>
		</PageBody>
		<FormFooter
			:label="spec.button"
			:note="spec.note"
			:error="error"
			:loading="saving"
			:disabled="!ready"
			@submit="save"
		/>
	</div>
</template>

<script setup>
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import ChoicePills from "@/components/ChoicePills.vue";
import CustomerPicker from "@/components/CustomerPicker.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import PageBody from "@/components/PageBody.vue";
import RecordPicker from "@/components/RecordPicker.vue";
import { errorText, post } from "@/utils/api";
import { contextFrom } from "@/utils/context";
import { formOptions, loadFormOptions } from "@/utils/options";
import { shrinkPhoto, uploadPrivate } from "@/utils/upload";

const route = useRoute();
const router = useRouter();
const kind = route.meta.kind;
const SPECS = {
	receipt: {
		title: "Receipt",
		subtitle: "Money a customer paid you",
		button: "Save receipt",
		note: "Receipts can't be saved from Sales One yet. Tell the office about the payment.",
	},
	"follow-up": {
		title: "Follow-up",
		subtitle: "A task with a date",
		button: "Save follow-up",
		note: "It shows on Today on that day.",
	},
	expense: {
		title: "Expense claim",
		subtitle: "A bill to claim",
		button: "Save claim",
		note: "Saved as a draft claim for your approver in HR.",
	},
};
const spec = computed(() => SPECS[kind]);
const today = dayjs().format("YYYY-MM-DD");

const party = ref(contextFrom(route));
const amount = ref("");
const mode = ref("Cheque");
const reference = ref("");
const title = ref("");
const date = ref(kind === "follow-up" ? dayjs().add(1, "day").format("YYYY-MM-DD") : today);
const expenseType = ref("");
const description = ref("");
const billPhoto = ref("");
const photoPreview = ref("");
const uploading = ref(false);
const saving = ref(false);
const error = ref("");

const ready = computed(() => {
	if (kind === "follow-up") return Boolean(title.value.trim() && date.value && party.value);
	if (kind === "expense")
		return Boolean(
			formOptions.has_employee &&
				expenseType.value &&
				Number(amount.value) > 0 &&
				!uploading.value
		);
	return false;
});

// the first type is picked when the list arrives
watch(
	() => formOptions.expense_types,
	(types) => {
		if (!expenseType.value && types.length) expenseType.value = types[0];
	},
	{ immediate: true }
);

async function addPhoto(event) {
	const file = event.target.files?.[0];
	if (!file) return;
	uploading.value = true;
	error.value = "";
	try {
		billPhoto.value = await uploadPrivate(await shrinkPhoto(file), "bill.jpg");
		photoPreview.value = URL.createObjectURL(file);
	} catch (e) {
		error.value = errorText(e, "The photo couldn't be added. Try again.");
	} finally {
		uploading.value = false;
	}
}

async function save() {
	saving.value = true;
	error.value = "";
	try {
		if (kind === "follow-up") {
			await post("sales_one.api.create.create_follow_up", {
				values: {
					title: title.value,
					due_date: date.value,
					reference_doctype: party.value.doctype,
					reference_docname: party.value.name,
				},
			});
			router.replace({
				name: party.value.doctype === "CRM Deal" ? "Deal" : "Lead",
				params: { name: party.value.name },
			});
		} else {
			await post("sales_one.api.create.create_expense", {
				values: {
					expense_type: expenseType.value,
					amount: amount.value,
					expense_date: date.value,
					description: description.value,
					bill_photo: billPhoto.value,
				},
			});
			router.replace({ name: "Me" });
		}
	} catch (e) {
		error.value = errorText(e, "That couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

if (kind === "expense") loadFormOptions().catch(() => {});
</script>
