<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			:title="spec.title"
			:subtitle="party ? `For ${party.title}` : spec.subtitle"
			back="Back"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<div class="form-page">
				<!-- receipt: money a customer paid -->
				<div v-if="kind === 'receipt'" class="form-columns">
					<div>
						<FormCard title="Payment">
							<FormField v-slot="{ id }" label="Customer">
								<CustomerPicker :id="id" v-model="party" />
							</FormField>
							<div class="grid gap-4 md:grid-cols-2">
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
									<ChoicePills
										v-model="mode"
										:options="['Cheque', 'NEFT', 'Cash']"
									/>
								</FormField>
							</div>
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
						</FormCard>
					</div>
					<div>
						<FormCard title="Proof">
							<FormField label="Photo of the cheque or slip">
								<div
									class="grid h-20 place-items-center rounded-field border border-dashed border-outline-gray-3 text-ink-gray-5"
								>
									<LucideCamera class="size-6" />
								</div>
							</FormField>
						</FormCard>
					</div>
				</div>

				<!-- follow-up: a CRM task with a date -->
				<div v-else-if="kind === 'follow-up'" class="form-columns">
					<div>
						<FormCard title="Task">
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
								<div class="flex flex-wrap items-center gap-2">
									<DateField
										:id="id"
										v-model="date"
										:min="today"
										class="md:!w-48"
										label="When"
									/>
									<ChoicePills
										v-if="isRoomy"
										v-model="day"
										:options="Object.keys(DAYS)"
										aria-label="Pick a day"
									/>
								</div>
							</FormField>
						</FormCard>
					</div>
					<div>
						<FormCard title="Deal or lead">
							<FormField v-slot="{ id }" label="For">
								<RecordPicker :id="id" v-model="party" />
							</FormField>
						</FormCard>
					</div>
				</div>
			</div>
		</PageBody>
		<FormFooter
			wide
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
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import DateField from "@/components/DateField.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import CustomerPicker from "@/components/CustomerPicker.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import PageBody from "@/components/PageBody.vue";
import RecordPicker from "@/components/RecordPicker.vue";
import { isRoomy } from "@/desktop";
import { errorText, post } from "@/utils/api";
import { contextFrom } from "@/utils/context";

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
};
const spec = computed(() => SPECS[kind]);
const today = dayjs().format("YYYY-MM-DD");

const party = ref(contextFrom(route));
const amount = ref("");
const mode = ref("Cheque");
const reference = ref("");
const title = ref("");
const date = ref(kind === "follow-up" ? dayjs().add(1, "day").format("YYYY-MM-DD") : today);
// the usual days in one click, on a tablet or laptop
const DAYS = { Today: 0, Tomorrow: 1, "In 3 days": 3, "Next week": 7 };
const inDays = (days) => dayjs().add(days, "day").format("YYYY-MM-DD");
const day = computed({
	get: () => Object.keys(DAYS).find((label) => inDays(DAYS[label]) === date.value) || "",
	set: (label) => label && (date.value = inDays(DAYS[label])),
});
const saving = ref(false);
const error = ref("");

const ready = computed(() => {
	if (kind === "follow-up") return Boolean(title.value.trim() && date.value && party.value);
	return false;
});

async function save() {
	saving.value = true;
	error.value = "";
	try {
		// only a follow-up saves here: receipts can't be saved from Sales One yet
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
	} catch (e) {
		error.value = errorText(e, "That couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}
</script>
