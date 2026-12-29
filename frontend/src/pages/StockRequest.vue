<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			:title="copy.title"
			back="Stock"
			:back-to="{ name: 'Stock' }"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
				<div
					v-for="n in 3"
					:key="n"
					class="h-12 animate-pulse rounded-field bg-surface-gray-2"
				/>
			</div>
			<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ error }}</p>
				<Button @click="load()">Try again</Button>
			</div>

			<div v-else class="form-page">
				<div class="form-columns">
					<div>
						<FormCard title="What the customer wants">
							<FormField v-slot="{ id }" label="Customer" :hint="copy.customerHint">
								<CustomerPicker :id="id" v-model="customer" />
							</FormField>

							<div class="grid gap-4 md:grid-cols-2">
								<FormField v-slot="{ id }" :label="`Customer wants (${row.uom})`">
									<input
										:id="id"
										v-model="wants"
										type="text"
										inputmode="decimal"
										class="field tabular-nums"
										placeholder="Quantity"
										autocomplete="off"
									/>
								</FormField>
								<p
									v-if="kind === 'enquiry' && madeToOrder"
									class="flex items-start gap-2 rounded-field bg-surface-amber-2 md:order-last md:col-span-2 px-3 py-2 text-sm text-ink-amber-8"
								>
									<LucideTriangleAlert
										class="mt-0.5 size-4 shrink-0"
										aria-hidden="true"
									/>
									<span class="min-w-0 flex-1">
										{{ MTO_FROM_KG }} kg and above is made to order.
										<router-link
											class="font-semibold underline"
											:to="requestRoute('mto', row, amount)"
											replace
										>
											Raise an MTO request
										</router-link>
									</span>
								</p>

								<FormField
									v-slot="{ id }"
									label="Needed by"
									hint="Leave empty when not known."
								>
									<DateField
										:id="id"
										v-model="neededBy"
										:min="today"
										label="Needed by"
										clearable
									/>
								</FormField>
							</div>
							<FormField v-slot="{ id }" label="Note">
								<textarea
									:id="id"
									v-model="note"
									rows="2"
									maxlength="500"
									class="field"
									:placeholder="copy.notePlaceholder"
								/>
							</FormField>

							<p
								v-if="kind === 'mto'"
								class="rounded-field bg-surface-gray-1 px-3 py-2.5 text-sm text-ink-gray-7"
							>
								The delivery date comes from the sales head. Do not promise a date
								to the customer before it is given.
							</p>
						</FormCard>
					</div>
					<div class="form-first">
						<!-- the colour asked for, with what there is to sell now -->
						<section class="panel flex items-center gap-3 p-4">
							<ColourDot :hex="row.hex" />
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="break-words text-base font-semibold text-ink-gray-9">
									{{ row.fabric }} · {{ row.colour || "No colour" }}
								</span>
								<span class="text-sm tabular-nums text-ink-gray-6">
									{{ quantity(row.available, row.uom) }} available now
								</span>
							</span>
							<StockStatus :status="row.status" />
						</section>
					</div>
				</div>
			</div>
		</PageBody>
		<FormFooter
			v-if="row"
			wide
			:label="copy.submit"
			:note="missing"
			:error="saveError"
			:disabled="!!missing"
			:loading="saving"
			@submit="save"
		/>
	</div>
</template>

<script setup>
// What a customer asked for, from a colour row of the Stock page: an enquiry to keep (so the team
// knows the demand, supplied or not) or a made-to-order request (sales_one/stock_requests.py).
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import DateField from "@/components/DateField.vue";
import ColourDot from "@/components/ColourDot.vue";
import CustomerPicker from "@/components/CustomerPicker.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import PageBody from "@/components/PageBody.vue";
import StockStatus from "@/components/StockStatus.vue";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { quantity } from "@/utils/format";
import { MTO_FROM_KG, isMadeToOrder, requestRoute } from "@/utils/stockRequest";
import { toast } from "@/utils/toast";

const COPY = {
	enquiry: {
		title: "Log enquiry",
		submit: "Log enquiry",
		method: "sales_one.api.stock.log_stock_enquiry",
		customerHint: "Who asked. Leave empty for a new contact.",
		notePlaceholder: "What the customer said",
		done: "Enquiry logged",
	},
	mto: {
		title: "MTO request",
		submit: "Send MTO request",
		method: "sales_one.api.stock.request_stock_mto",
		customerHint: "",
		notePlaceholder: "Repeat order, same shade as last time",
		done: "MTO request sent",
	},
};

const props = defineProps({ kind: { type: String, required: true } });
const route = useRoute();
const router = useRouter();
const copy = computed(() => COPY[props.kind] || COPY.enquiry);
const today = dayjs().format("YYYY-MM-DD");
const row = ref(null);
const loading = ref(false);
const error = ref("");
const customer = ref(null);
const wants = ref(String(route.query.quantity || ""));
const neededBy = ref("");
const note = ref("");
const saving = ref(false);
const saveError = ref("");

const amount = computed(() => parseFloat(wants.value) || 0);
const madeToOrder = computed(() => isMadeToOrder(amount.value, row.value?.uom));
// what still stops the save, said above the button
const missing = computed(() => {
	if (props.kind === "mto" && !customer.value) return "Pick the customer first.";
	if (amount.value <= 0) return "Type the quantity the customer wants.";
	return "";
});

// digits and one dot only
watch(wants, (value) => {
	const clean = value.replace(/[^\d.]/g, "").replace(/(\..*)\./g, "$1");
	if (clean !== value) wants.value = clean;
});

async function load() {
	const pair = [String(route.query.fabric || ""), String(route.query.colour || "")];
	loading.value = true;
	error.value = "";
	try {
		const rows = await get("sales_one.api.stock.get_stock_list", {
			pairs: JSON.stringify([pair]),
		});
		row.value = rows[0] || null;
		if (!row.value) error.value = "This stock line was not found. Open it from Stock again.";
	} catch (e) {
		error.value = errorText(e, "The stock couldn't be loaded. Check your connection.");
	} finally {
		loading.value = false;
	}
}

async function save() {
	saving.value = true;
	saveError.value = "";
	try {
		await post(copy.value.method, {
			fabric: row.value.fabric,
			colour: row.value.colour,
			quantity: amount.value,
			customer: customer.value?.name || null,
			needed_by: neededBy.value || null,
			note: note.value.trim() || null,
		});
		toast.success(copy.value.done);
		router.replace({ name: "StockRequests" });
	} catch (e) {
		saveError.value = errorText(e, "It couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

load();
</script>
