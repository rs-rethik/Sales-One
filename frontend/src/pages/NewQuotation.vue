<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			:title="isOrder ? 'New sales order' : 'New quotation'"
			:subtitle="fromQuotation && `From quotation ${fromQuotation}`"
			back="Back"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<div class="form-page">
				<div class="form-columns">
					<div>
						<FormCard title="Customer">
							<LockedText
								v-if="fromQuotation"
								:text="party?.title || 'Loading…'"
								aria-label="Customer"
							/>
							<div v-else class="flex flex-col gap-1.5">
								<!-- a tablet or laptop has the card's own title -->
								<label
									for="selling-customer"
									class="text-sm font-medium text-ink-gray-8 md:sr-only"
									>Customer</label
								>
								<CustomerPicker id="selling-customer" v-model="party" />
							</div>
							<p v-if="fromRecord && start" class="text-sm text-ink-gray-6">
								From
								<router-link :to="recordPage" class="text-brand-ink underline">{{
									party.name
								}}</router-link
								>, for the customer {{ start.customer_name }}.
							</p>
							<p
								v-if="start?.long_overdue"
								class="flex items-start gap-1.5 rounded-field bg-surface-amber-1 px-3 py-2 text-sm text-ink-amber-8"
							>
								<LucideTriangleAlert class="mt-0.5 size-4 shrink-0" />
								{{ exactMoney(start.long_overdue) }} is overdue by more than 60
								days.
							</p>
							<div
								v-if="startError"
								class="flex flex-col items-start gap-2 rounded-field bg-surface-red-1 px-3 py-2.5"
							>
								<p role="alert" class="text-sm text-ink-red-8">{{ startError }}</p>
								<Button @click="load">Try again</Button>
							</div>
						</FormCard>

						<FormCard>
							<div class="flex min-h-6 items-center justify-between gap-3">
								<h2 class="text-base font-semibold text-ink-gray-9">
									Items
									<span
										v-if="lines.length"
										class="font-normal text-ink-gray-5"
										>{{ lines.length }}</span
									>
								</h2>
								<Button
									v-if="lines.length && !fixed"
									class="-my-1"
									@click="picking = true"
								>
									<template #prefix><LucidePlus class="size-4" /></template>
									Add items
								</Button>
							</div>
							<p v-if="fromQuotation" class="-mt-3 text-sm text-ink-gray-6">
								At the quoted rates. Order all that is left, or less now; 0 leaves
								a line out.
							</p>
							<p v-else-if="rule" class="-mt-3 text-sm text-ink-gray-6">
								As on the deal: each quantity can differ by {{ rule.tolerance }}%,
								and the rate can change.
							</p>
							<p
								v-if="dealGap"
								role="alert"
								class="rounded-field bg-surface-amber-1 px-3 py-2 text-sm text-ink-amber-8"
							>
								{{ dealGap }}
								<router-link :to="recordPage" class="font-medium underline"
									>Open the deal</router-link
								>
							</p>
							<div
								v-if="loading && !lines.length"
								class="flex flex-col gap-3"
								aria-busy="true"
								aria-label="Loading"
							>
								<div
									v-for="n in 2"
									:key="n"
									class="h-14 animate-pulse rounded-field bg-surface-gray-2"
								/>
							</div>
							<SellingLines
								v-else-if="lines.length"
								:lines="lines"
								:limits="limits"
								:fixed="fixed"
								@change="change"
								@remove="(index) => lines.splice(index, 1)"
							/>
							<button
								v-else-if="!fixed"
								type="button"
								class="flex w-full flex-col items-center gap-1 rounded-card border border-dashed border-outline-gray-3 px-4 py-8 text-center hover:bg-surface-gray-1"
								@click="picking = true"
							>
								<LucidePackageSearch class="size-6 text-ink-gray-5" />
								<span class="text-base font-semibold text-brand-ink"
									>Add items</span
								>
								<span class="text-sm text-ink-gray-6"
									>Search a fabric, colour, dia or item code, with its
									stock</span
								>
							</button>
						</FormCard>

						<section
							v-if="lines.length"
							class="desk-card rounded-card max-md:bg-surface-gray-2 max-md:p-4 md:!p-5"
							aria-label="Total"
						>
							<dl class="flex flex-col gap-1.5 md:ml-auto md:w-full md:max-w-sm">
								<div
									v-if="totalQty"
									class="flex justify-between gap-3 text-base text-ink-gray-7"
								>
									<dt>Quantity</dt>
									<dd class="text-right tabular-nums">{{ totalQty }}</dd>
								</div>
								<div class="flex justify-between gap-3 text-base text-ink-gray-7">
									<dt>Total before tax</dt>
									<dd class="tabular-nums">{{ exactMoney(total) }}</dd>
								</div>
								<!-- the last figures stay, faded, while the new ones are worked out -->
								<template v-if="totals && !totalsError">
									<div
										v-for="tax in totals.taxes"
										:key="tax.label"
										class="flex justify-between gap-3 text-base text-ink-gray-7 transition-opacity"
										:class="counting && 'opacity-40'"
									>
										<dt class="min-w-0 break-words">
											{{ tax.label
											}}<template v-if="tax.rate">
												· {{ tax.rate }}%</template
											>
										</dt>
										<dd class="shrink-0 tabular-nums">
											{{ exactMoney(tax.amount, totals.currency) }}
										</dd>
									</div>
									<div
										v-if="totals.rounding"
										class="flex justify-between gap-3 text-base text-ink-gray-7 transition-opacity"
										:class="counting && 'opacity-40'"
									>
										<dt>Rounding</dt>
										<dd class="tabular-nums">
											{{ exactMoney(totals.rounding, totals.currency) }}
										</dd>
									</div>
									<div
										class="mt-1.5 flex items-baseline justify-between gap-3 border-t border-outline-gray-2 pt-3 transition-opacity"
										:class="counting && 'opacity-40'"
									>
										<dt class="text-base font-semibold text-ink-gray-9">
											Total
										</dt>
										<dd class="text-xl font-bold tabular-nums text-ink-gray-9">
											{{ exactMoney(totals.grand_total, totals.currency) }}
										</dd>
									</div>
								</template>
							</dl>
							<div
								v-if="totalsError"
								class="mt-2 flex flex-col items-start gap-2 text-sm text-ink-red-7"
							>
								<p role="alert">
									The tax couldn't be worked out. {{ totalsError }}
								</p>
								<Button @click="count">Try again</Button>
							</div>
							<p v-else-if="!totals" class="mt-1 text-sm text-ink-gray-6">
								{{
									counting
										? "Working out the tax…"
										: "The tax shows once the customer, quantities and rates are in."
								}}
							</p>
							<p
								v-else-if="!totals.taxes.length && !counting"
								class="mt-2 rounded-field bg-surface-amber-1 px-3 py-2 text-sm text-ink-amber-8"
							>
								ERPNext adds no tax here. Check the customer's address and the
								items' tax.
							</p>
						</section>
					</div>

					<div>
						<FormCard :title="isOrder ? 'Order details' : 'Quotation details'">
							<div class="fields">
								<FormField
									v-slot="{ id }"
									:label="isOrder ? 'Delivery date' : 'Valid till'"
								>
									<input
										:id="id"
										v-model="date"
										type="date"
										:min="today"
										class="field"
									/>
								</FormField>
								<div
									v-if="loading && !start"
									class="h-11 animate-pulse rounded-field bg-surface-gray-2"
								/>
								<FormField
									v-for="field in start?.fields || []"
									:key="field.fieldname"
									v-slot="{ id }"
									:label="field.label"
									:hint="hintOf(field)"
								>
									<SelectField
										v-if="field.options"
										:id="id"
										v-model="answers[field.fieldname]"
										:options="field.options"
										:label="field.label"
										placeholder="Pick one"
									/>
									<textarea
										v-else-if="['Small Text', 'Text'].includes(field.type)"
										:id="id"
										v-model="answers[field.fieldname]"
										rows="2"
										class="field"
									/>
									<input
										v-else
										:id="id"
										v-model="answers[field.fieldname]"
										:type="field.type === 'Date' ? 'date' : 'text'"
										class="field"
									/>
								</FormField>
							</div>
							<p v-if="!party" class="text-sm text-ink-gray-6">
								Pick the customer to fill the rest from their last
								{{ isOrder ? "order" : "quotation" }}.
							</p>
							<p v-else-if="filledFrom" class="text-sm text-ink-gray-6">
								Filled from {{ filledFrom }}, this customer's last one. Change what
								is different.
							</p>
						</FormCard>
					</div>
				</div>
			</div>
		</PageBody>

		<footer class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base">
			<div class="page-frame">
				<div
					class="page-col flex flex-col gap-2 py-3 md:flex-row md:items-center md:justify-end md:gap-4"
					:class="!isRoomy && 'page-col-sm'"
				>
					<p
						v-if="error"
						role="alert"
						class="max-h-32 overflow-y-auto whitespace-pre-line text-sm text-ink-red-7 max-md:text-center"
					>
						{{ error }}
					</p>
					<p v-else class="text-sm text-ink-gray-6 max-md:text-center">
						{{ problem || nextText }}
					</p>
					<div class="flex shrink-0 gap-2">
						<Button
							v-if="isOrder"
							:variant="step ? 'subtle' : 'solid'"
							size="lg"
							class="btn-lg max-md:flex-1"
							:disabled="Boolean(problem) || Boolean(saving)"
							:loading="saving === 'draft'"
							@click="submit(false)"
						>
							Save draft
						</Button>
						<Button
							v-if="step || !isOrder"
							variant="solid"
							size="lg"
							class="btn-lg max-md:flex-1"
							:disabled="Boolean(problem) || Boolean(saving)"
							:loading="saving === 'submit'"
							@click="submit(true)"
						>
							{{ stepLabel }}
						</Button>
					</div>
				</div>
			</div>
		</footer>
		<ProductPicker
			v-if="!fixed"
			v-model="picking"
			v-model:lines="lines"
			title="Add items"
			:customer="start?.customer || ''"
			:subtitle="start ? `For ${start.customer_name}` : ''"
			:on="isOrder ? 'order' : 'quotation'"
			deal
		/>
	</div>
</template>

<script setup>
// A new quotation or sales order on one page: the customer, the items, and what the site needs to know.
// It opens empty, for a customer, deal or lead, with one item (Stock), or from a submitted quotation,
// whose customer, items and rates are fixed.
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import CustomerPicker from "@/components/CustomerPicker.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import LockedText from "@/components/LockedText.vue";
import PageBody from "@/components/PageBody.vue";
import ProductPicker from "@/components/ProductPicker.vue";
import SelectField from "@/components/SelectField.vue";
import SellingLines from "@/components/SellingLines.vue";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { contextFrom } from "@/utils/context";
import { dealLimits, notOrdered } from "@/utils/dealMatch";
import { exactMoney, quantity } from "@/utils/format";
import { lineAmount, unitLabel } from "@/utils/quickDeal";
import { toast } from "@/utils/toast";

const route = useRoute();
const router = useRouter();
const isOrder = Boolean(route.meta.order);
const doctype = isOrder ? "Sales Order" : "Quotation";
const fromQuotation = isOrder ? String(route.query.quotation || "") : "";
const today = dayjs().format("YYYY-MM-DD");

const party = ref(contextFrom(route));
const lines = ref([]);
const date = ref(
	dayjs()
		.add(isOrder ? 7 : 15, "day")
		.format("YYYY-MM-DD")
);
// what the server says the document starts with (sales_one/selling.py), and the answers to its fields
const start = ref(null);
const answers = reactive({});
const loading = ref(false);
const startError = ref("");
const blocked = ref("");
const picking = ref(false);
const saving = ref("");
const error = ref("");

const fromRecord = computed(() => ["CRM Deal", "CRM Lead"].includes(party.value?.doctype));
const recordPage = computed(() => ({
	name: party.value?.doctype === "CRM Lead" ? "Lead" : "Deal",
	params: { name: party.value?.name },
}));
const rule = computed(() => start.value?.deal || null);
const fixed = computed(() => Boolean(fromQuotation || rule.value));

// --- loading --------------------------------------------------------------------------------------

let asked = 0;
async function load() {
	const ask = ++asked;
	start.value = null;
	startError.value = "";
	for (const key of Object.keys(answers)) delete answers[key];
	if (!party.value && !fromQuotation) return (loading.value = false);
	loading.value = true;
	try {
		const [begin, quoted] = await Promise.all([
			get("sales_one.api.create.get_selling_start", {
				doctype,
				...(fromQuotation
					? { quotation: fromQuotation }
					: { party_doctype: party.value.doctype, party: party.value.name }),
			}),
			fromQuotation &&
				get("sales_one.api.create.get_document", {
					doctype: "Quotation",
					name: fromQuotation,
				}),
		]);
		if (ask !== asked) return;
		if (quoted) takeQuotation(quoted, begin);
		else if (fromRecord.value) lines.value = begin.lines;
		for (const field of begin.fields) answers[field.fieldname] = field.value;
		start.value = begin;
	} catch (e) {
		if (ask === asked)
			startError.value = errorText(e, "The details couldn't be loaded. Try again.");
	} finally {
		if (ask === asked) loading.value = false;
	}
}

// what is left to order on each line, at the quoted rate
function takeQuotation(doc, begin) {
	party.value = { doctype: "Customer", name: begin.customer, title: begin.customer_name };
	blocked.value = doc.order_block || "";
	lines.value = doc.lines
		.filter((line) => line.left_to_order > 0)
		.map((line) => ({
			item_name: line.item_name,
			commercial_name: line.commercial_name,
			description: line.description,
			...begin.items[line.item_code],
			quotation_item: line.name,
			item_code: line.item_code,
			uom: line.uom,
			rate: line.rate,
			max: line.left_to_order,
			qty: line.left_to_order,
		}));
}

// from Stock or Ask AI: the item asked about starts the list, with the asked quantity
async function addItem(code, qty) {
	try {
		const { rows } = await get("sales_one.api.stock.search_items", { text: code });
		const item = rows.find((row) => row.name === code);
		if (!item || lines.value.some((line) => line.item_code === code)) return;
		lines.value.push({
			item_code: item.name,
			item_name: item.item_name || item.name,
			fabric: item.commercial_name || "",
			description: item.description || "",
			colour: item.color || "",
			width: item.width || "",
			uom: item.stock_uom,
			available: item.available,
			rate: item.rate || null,
			qty: Number(qty) || null,
		});
	} catch {
		/* the salesperson adds the item by hand */
	}
}

if (!fromQuotation) watch(party, load);
load();
if (!fromQuotation && route.query.item) addItem(String(route.query.item), route.query.qty);

// --- the form -------------------------------------------------------------------------------------

function change(index, values) {
	lines.value = lines.value.map((line, at) => (at === index ? { ...line, ...values } : line));
}

const limits = computed(() => (rule.value ? dealLimits(rule.value, lines.value) : []));
// what only the deal can put right
const dealGap = computed(() => {
	if (!rule.value) return "";
	if (rule.value.unknown.length)
		return `The deal has a line with no stock item: ${rule.value.unknown.join(
			", "
		)}. Correct it there first.`;
	const missing = notOrdered(rule.value, lines.value);
	return missing.length
		? `${missing.join(", ")} is on the deal but can't be ordered here. Correct the deal first.`
		: "";
});

const total = computed(() => lines.value.reduce((sum, line) => sum + lineAmount(line), 0));
// "450 kg + 20 Pcs"
const totalQty = computed(() => {
	const units = {};
	for (const line of lines.value) {
		const unit = unitLabel(line.uom);
		if (line.qty > 0) units[unit] = (units[unit] || 0) + line.qty;
	}
	return Object.entries(units)
		.map(([unit, qty]) => quantity(qty, unit))
		.join(" + ");
});

// the taxes and the total with them, as ERPNext will save them: asked again as the lines change
const totals = ref(null);
const totalsError = ref("");
const counting = ref(false);
const items = computed(() =>
	lines.value.map((line) =>
		fromQuotation
			? { quotation_item: line.quotation_item, qty: line.qty || 0 }
			: { item_code: line.item_code, qty: line.qty, rate: line.rate }
	)
);
const countable = computed(
	() =>
		Boolean(start.value) &&
		(fromQuotation
			? lines.value.some((line) => line.qty > 0) &&
			  lines.value.every((line) => !(line.qty > line.max))
			: lines.value.length > 0 &&
			  lines.value.every((line) => line.qty > 0 && line.rate != null))
);
const source = () => (fromQuotation ? { quotation: fromQuotation } : { party: party.value });
let counted = 0;
let countTimer = null;
async function count() {
	const ask = ++counted;
	counting.value = true;
	totalsError.value = "";
	try {
		const result = await post("sales_one.api.create.get_selling_totals", {
			doctype,
			values: {
				...source(),
				items: items.value,
				fields: { company_address: answers.company_address },
			},
		});
		if (ask === counted) totals.value = result;
	} catch (e) {
		if (ask === counted) totalsError.value = errorText(e, "Check the connection.");
	} finally {
		if (ask === counted) counting.value = false;
	}
}
watch(
	() =>
		countable.value &&
		JSON.stringify([start.value.customer, items.value, answers.company_address]),
	(ready) => {
		clearTimeout(countTimer);
		counted++;
		totalsError.value = "";
		counting.value = Boolean(ready);
		if (ready) countTimer = setTimeout(count, 400);
		else totals.value = null;
	}
);
onBeforeUnmount(() => clearTimeout(countTimer));

const filledFrom = computed(() => start.value?.fields.find((field) => field.last)?.last || "");
const hintOf = (field) => {
	if (field.fieldname === "company_address")
		return "With the customer's state, it decides CGST and SGST, or IGST.";
	return field.options && !field.options.length
		? "None is saved yet. Add one in ERPNext first."
		: "";
};
// a series the office bills from another address takes that address with it, unless one was picked here
let followed = "";
let usualAddress = "";
watch([start, () => answers.naming_series], ([begin, series], [before]) => {
	if (!begin) return;
	if (begin !== before) {
		followed = usualAddress = answers.company_address;
		// an order from a quotation starts at the quotation's address
		if (fromQuotation) return;
	}
	if (!usualAddress || answers.company_address !== followed) return;
	followed = answers.company_address = begin.billed_from[series] || usualAddress;
});

// the first thing still missing, said in the footer
const problem = computed(() => {
	if (blocked.value) return blocked.value;
	if (!party.value && !fromQuotation) return "Pick the customer.";
	if (startError.value) return "The customer's details are missing. See above.";
	if (!start.value) return "Loading…";
	if (dealGap.value) return "The deal needs a correction first. See above.";
	if (!lines.value.length) return "Add at least one item.";
	if (fromQuotation) {
		if (lines.value.some((line) => line.qty > line.max))
			return "A quantity is more than what is left to order.";
		if (!lines.value.some((line) => line.qty > 0)) return "Type a quantity to order.";
	} else {
		if (lines.value.some((line) => !(line.qty > 0))) return "Type the quantity of every item.";
		if (limits.value.some((limit) => limit?.off))
			return `A quantity is more than ${rule.value.tolerance}% away from the deal.`;
		if (lines.value.some((line) => line.rate == null)) return "Type the rate of every item.";
	}
	if (!date.value) return isOrder ? "Pick the delivery date." : "Pick the valid till date.";
	const empty = start.value.fields.find((field) => !answers[field.fieldname]?.trim());
	return empty ? `Fill in ${empty.label}.` : "";
});

// Submit, or the first step of the site's workflow, which can depend on the series
const step = computed(() => {
	if (!start.value) return "Submit";
	const { steps, step: usual } = start.value;
	const series = answers.naming_series;
	return series && series in steps ? steps[series] : usual;
});
const stepLabel = computed(() =>
	!step.value || step.value === "Submit"
		? `Submit ${isOrder ? "order" : "quotation"}`
		: step.value
);
const nextText = computed(() => {
	if (!step.value) return "It is saved as a draft for the office to take on.";
	if (step.value === "Submit")
		return `Once submitted, the ${isOrder ? "order" : "quotation"} can't be edited.`;
	return "This series needs approval: the order goes on to the next person.";
});

async function submit(final) {
	saving.value = final ? "submit" : "draft";
	error.value = "";
	const values = {
		...source(),
		[isOrder ? "delivery_date" : "valid_till"]: date.value,
		fields: { ...answers },
		items: items.value,
		...(isOrder && { submit: final }),
	};
	try {
		const made = await post(
			`sales_one.api.create.${isOrder ? "create_sales_order" : "create_quotation"}`,
			{ values }
		);
		toast.success(
			!final
				? `${made.name} saved as a draft`
				: step.value === "Submit"
				? `${made.name} submitted`
				: `${made.name}: ${made.state}`
		);
		// the new document's page links back to its customer, deal and quotation
		router.replace({
			name: isOrder ? "Order" : "Quotation",
			params: { name: made.name },
		});
	} catch (e) {
		error.value = errorText(e, "It couldn't be saved. Try again.");
	} finally {
		saving.value = "";
	}
}
</script>

<style scoped>
.fields {
	display: grid;
	gap: 1rem;
}
/* a tablet, where the details take the whole width (form-page in theme.css) */
@container (min-width: 36rem) and (max-width: 51.99rem) {
	.fields {
		grid-template-columns: repeat(2, minmax(0, 1fr));
	}
}
</style>
