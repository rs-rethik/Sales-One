<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="Expense claim"
			subtitle="All the bills of a trip or a day, in one claim"
			back="Back"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<p
				v-if="formOptions.loaded && !formOptions.has_employee"
				role="alert"
				class="rounded-card bg-surface-amber-1 px-4 py-3 text-base text-ink-amber-8"
			>
				Your user isn't linked to an Employee in HR yet, so claims can't be saved. Ask HR
				to link it.
			</p>
			<p
				v-else-if="formOptions.loaded && !formOptions.expense_approver"
				role="status"
				class="rounded-card bg-surface-amber-1 px-4 py-3 text-base text-ink-amber-8"
			>
				HR hasn't set who approves your expenses. The claim saves as a draft, but nobody
				can approve it until HR sets your expense approver. Ask HR.
			</p>

			<div class="form-page">
				<div class="form-columns">
					<div>
						<section
							v-for="(bill, index) in bills"
							:key="bill.key"
							class="panel flex flex-col gap-4 p-4 md:p-5"
							:aria-label="`Bill ${index + 1}`"
						>
							<div class="flex items-center gap-2">
								<h2 class="flex-1 text-base font-semibold text-ink-gray-9">
									Bill {{ index + 1 }}
								</h2>
								<button
									v-if="bills.length > 1"
									type="button"
									class="tap rounded-control px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
									:aria-label="`Remove bill ${index + 1}`"
									@click="bills.splice(index, 1)"
								>
									Remove
								</button>
							</div>
							<div class="grid gap-4 md:grid-cols-2">
								<FormField v-slot="{ id }" label="Type">
									<SelectField
										:id="id"
										v-model="bill.expense_type"
										:options="formOptions.expense_types"
										label="Type of expense"
									/>
								</FormField>
								<div class="grid grid-cols-2 gap-3">
									<FormField v-slot="{ id }" label="Amount (₹)">
										<input
											:id="id"
											v-model="bill.amount"
											type="number"
											min="0"
											inputmode="decimal"
											class="field tabular-nums"
											placeholder="0"
										/>
									</FormField>
									<FormField v-slot="{ id }" label="Bill date">
										<DateField
											:id="id"
											v-model="bill.expense_date"
											:max="today"
											label="Bill date"
										/>
									</FormField>
								</div>
								<FormField v-slot="{ id }" label="What it was for">
									<input
										:id="id"
										v-model="bill.description"
										type="text"
										class="field"
										placeholder="Lunch with the buyer at KPR Knits"
									/>
								</FormField>
								<PhotoUpload
									v-model="bill.bill_photo"
									v-model:busy="bill.uploading"
									compact
									action="Add photo"
									file-name="bill.jpg"
									prompt="Photo of the bill"
									:alt="`Bill ${index + 1} photo`"
								/>
							</div>
						</section>

						<button
							v-if="bills.length < MAX_BILLS"
							type="button"
							class="panel flex items-center justify-center gap-2 px-4 py-3 text-base font-medium text-brand-ink hover:bg-surface-gray-1 active:bg-surface-gray-2"
							@click="addBill"
						>
							<LucidePlus class="size-4" /> Add another bill
						</button>
					</div>
					<div v-if="isRoomy">
						<FormCard title="This claim">
							<dl class="flex flex-col gap-2.5 text-base">
								<div
									v-for="(bill, index) in bills"
									:key="bill.key"
									class="flex items-baseline gap-3"
								>
									<dt class="min-w-0 flex-1 truncate text-ink-gray-7">
										{{ index + 1 }}. {{ bill.expense_type || "No type yet" }}
									</dt>
									<dd class="shrink-0 tabular-nums text-ink-gray-9">
										{{ rupees(bill.amount) }}
									</dd>
								</div>
								<div
									class="flex items-baseline gap-3 border-t border-outline-gray-2 pt-3 font-semibold text-ink-gray-9"
								>
									<dt class="flex-1">Total</dt>
									<dd class="text-lg tabular-nums">{{ rupees(total) }}</dd>
								</div>
							</dl>
							<p
								v-if="formOptions.expense_approver"
								class="break-words text-sm text-ink-gray-6"
							>
								Goes to {{ formOptions.expense_approver }} to approve.
							</p>
						</FormCard>
					</div>
				</div>
			</div>
		</PageBody>
		<FormFooter
			label="Save claim"
			wide
			:note="note"
			:error="error"
			:loading="saving"
			:disabled="!ready"
			@submit="save"
		/>
	</div>
</template>

<script setup>
import dayjs from "dayjs";
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import DateField from "@/components/DateField.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import PageBody from "@/components/PageBody.vue";
import PhotoUpload from "@/components/PhotoUpload.vue";
import SelectField from "@/components/SelectField.vue";
import { isRoomy } from "@/desktop";
import { errorText, post } from "@/utils/api";
import { rupees } from "@/utils/format";
import { formOptions, loadFormOptions } from "@/utils/options";
import { toast } from "@/utils/toast";

// the server takes as many (sales_one/expenses.py)
const MAX_BILLS = 20;
const router = useRouter();
const today = dayjs().format("YYYY-MM-DD");

let nextKey = 0;
const newBill = (expenseType = "") =>
	reactive({
		key: nextKey++,
		expense_type: expenseType,
		amount: "",
		expense_date: today,
		description: "",
		bill_photo: "",
		uploading: false,
	});
const bills = ref([newBill()]);
const saving = ref(false);
const error = ref("");

const total = computed(() => bills.value.reduce((sum, b) => sum + (Number(b.amount) || 0), 0));
const complete = (bill) => Boolean(bill.expense_type) && Number(bill.amount) > 0;
const ready = computed(
	() =>
		formOptions.has_employee &&
		bills.value.every(complete) &&
		!bills.value.some((b) => b.uploading)
);
const note = computed(() => {
	const count = bills.value.length;
	const sum = `${count} ${count === 1 ? "bill" : "bills"} · ${rupees(total.value)}`;
	if (!bills.value.every(complete)) return `${sum}. Every bill needs a type and an amount.`;
	return formOptions.expense_approver
		? `${sum}. Saved as a draft for ${formOptions.expense_approver} to approve.`
		: `${sum}. Saved as a draft.`;
});

// the first bill starts on the first type once the list arrives; a new bill takes the last one's type
watch(
	() => formOptions.expense_types,
	(types) => {
		const first = bills.value[0];
		if (first && !first.expense_type && types.length) first.expense_type = types[0];
	},
	{ immediate: true }
);

function addBill() {
	bills.value.push(newBill(bills.value.at(-1)?.expense_type || ""));
}

async function save() {
	saving.value = true;
	error.value = "";
	try {
		const result = await post("sales_one.api.create.create_expense", {
			values: {
				bills: bills.value.map((b) => ({
					expense_type: b.expense_type,
					amount: b.amount,
					expense_date: b.expense_date,
					description: b.description,
					bill_photo: b.bill_photo,
				})),
			},
		});
		toast.success(`Claim ${result.name} saved`);
		router.replace({ name: "Claims" });
	} catch (e) {
		error.value = errorText(e, "The claim couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

loadFormOptions().catch(() => {
	error.value = "The expense types couldn't be loaded. Go back and open the form again.";
});
</script>
