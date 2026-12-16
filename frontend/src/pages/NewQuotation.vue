<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			:title="isOrder ? 'Sales order' : 'Quotation'"
			:subtitle="subtitle"
			back="Back"
			width="sm"
		>
			<ol class="grid grid-cols-3 gap-1.5" aria-label="Steps">
				<li v-for="(label, index) in STEPS" :key="label">
					<button
						type="button"
						class="tap flex w-full flex-col gap-1 text-left"
						:disabled="index > maxStep || (fromQuotation && index === 0)"
						@click="step = index"
					>
						<span
							class="h-1 rounded-full"
							:class="index <= step ? 'bg-surface-gray-10' : 'bg-surface-gray-3'"
						/>
						<span
							class="text-sm"
							:class="
								index === step ? 'font-medium text-ink-gray-9' : 'text-ink-gray-5'
							"
							>{{ label }}</span
						>
					</button>
				</li>
			</ol>

			<!-- 1. who it's for -->
			<template v-if="step === 0">
				<FormField v-slot="{ id }" label="Customer">
					<CustomerPicker :id="id" v-model="party" />
				</FormField>
				<p v-if="party && party.doctype !== 'Customer'" class="text-sm text-ink-gray-6">
					Made from the {{ party.doctype === "CRM Deal" ? "deal" : "lead" }}: the deal's
					ERPNext customer is used.
				</p>
			</template>

			<!-- 2. items, with stock and the price-list rate -->
			<template v-else-if="step === 1">
				<p v-if="fromQuotation" class="text-sm text-ink-gray-6">
					The quoted items and rates. Order all that is left, or less now and the rest
					later; set a line to 0 to leave it out.
				</p>
				<div v-else class="relative">
					<input
						v-model="text"
						type="search"
						class="field"
						placeholder="Add an item by name or code"
						autocomplete="off"
					/>
					<ul
						v-if="found.length"
						class="panel absolute inset-x-0 top-full z-10 mt-1 flex max-h-72 flex-col overflow-y-auto"
					>
						<li v-for="item in found" :key="item.name">
							<button
								type="button"
								class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2.5 text-left first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
								@click="add(item)"
							>
								<ItemThumb :image="item.image" />
								<span class="flex min-w-0 flex-1 flex-col">
									<span class="truncate text-base text-ink-gray-9">{{
										item.item_name
									}}</span>
									<span class="truncate text-sm text-ink-gray-6"
										>{{
											quantity(item.available, item.stock_uom)
										}}
										available</span
									>
								</span>
								<span
									v-if="item.rate"
									class="shrink-0 text-sm tabular-nums text-ink-gray-7"
									>{{ inr(item.rate) }}</span
								>
							</button>
						</li>
					</ul>
				</div>

				<p
					v-if="!lines.length"
					class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
				>
					Search above to add items. Each item shows its stock and list rate.
				</p>
				<section
					v-for="(line, index) in lines"
					:key="line.quotation_item || line.item_code"
					class="panel flex flex-col gap-3 p-4"
				>
					<div class="flex items-start gap-3">
						<div class="flex min-w-0 flex-1 flex-col">
							<span class="text-base font-medium text-ink-gray-9">{{
								line.item_name
							}}</span>
							<span v-if="line.quotation_item" class="text-sm text-ink-gray-6">
								{{ quantity(line.max, line.uom) }} left to order on
								{{ fromQuotation }}
							</span>
							<span
								v-else
								class="text-sm"
								:class="short(line) ? 'text-ink-red-7' : 'text-ink-gray-6'"
							>
								{{ quantity(line.available, line.uom) }} available<template
									v-if="short(line)"
								>
									· {{ quantity(short(line), line.uom) }} short</template
								>
							</span>
						</div>
						<button
							type="button"
							class="grid size-8 shrink-0 place-items-center rounded-full text-ink-gray-5 hover:bg-surface-gray-2 active:bg-surface-gray-3"
							:aria-label="`Remove ${line.item_name}`"
							@click="lines.splice(index, 1)"
						>
							<LucideX class="size-4" />
						</button>
					</div>
					<div class="grid grid-cols-2 gap-3">
						<FormField :label="`Quantity (${line.uom})`">
							<div
								class="flex items-center rounded-field border border-outline-gray-2"
							>
								<button
									type="button"
									class="grid size-11 place-items-center text-ink-gray-7"
									aria-label="Less"
									@click="line.qty = Math.max(0, line.qty - step10(line))"
								>
									<LucideMinus class="size-4" />
								</button>
								<input
									v-model.number="line.qty"
									type="number"
									min="0"
									:max="line.max"
									inputmode="decimal"
									class="w-full min-w-0 border-0 bg-transparent text-center text-base tabular-nums text-ink-gray-9 focus:outline-none focus:ring-0"
								/>
								<button
									type="button"
									class="grid size-11 place-items-center text-ink-gray-7"
									aria-label="More"
									@click="line.qty = capped(line, line.qty + step10(line))"
								>
									<LucidePlus class="size-4" />
								</button>
							</div>
						</FormField>
						<FormField
							v-if="line.quotation_item"
							:label="`Quoted rate (₹/${line.uom})`"
						>
							<p
								class="flex h-11 items-center text-base tabular-nums text-ink-gray-9"
							>
								{{ inr(line.rate) }}
							</p>
						</FormField>
						<FormField v-else v-slot="{ id }" :label="`Rate (₹/${line.uom})`">
							<input
								:id="id"
								v-model.number="line.rate"
								type="number"
								min="0"
								inputmode="decimal"
								class="field tabular-nums"
							/>
						</FormField>
					</div>
					<p
						v-if="line.max != null && line.qty > line.max"
						class="text-sm text-ink-red-7"
					>
						Only {{ quantity(line.max, line.uom) }} is left to order.
					</p>
					<p
						v-if="line.list_rate"
						class="flex items-center gap-2 text-sm text-ink-gray-6"
					>
						List {{ inr(line.list_rate) }}
						<template v-if="discount(line) > 0">
							· {{ discount(line) }}% off
							<span
								class="rounded-full bg-surface-amber-2 px-2 py-0.5 text-xs font-medium text-ink-amber-8"
								>Below list price</span
							>
						</template>
					</p>
				</section>
			</template>

			<!-- 3. review -->
			<template v-else>
				<section class="panel flex flex-col">
					<div class="flex items-center gap-3 px-4 py-3">
						<InitialsAvatar :name="party?.title" size="sm" />
						<span
							class="min-w-0 flex-1 truncate text-base font-medium text-ink-gray-9"
							>{{ party?.title }}</span
						>
					</div>
					<div
						v-for="line in ordered"
						:key="line.quotation_item || line.item_code"
						class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5"
					>
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{
								line.item_name
							}}</span>
							<span class="text-sm text-ink-gray-6"
								>{{ quantity(line.qty, line.uom) }} × {{ inr(line.rate) }}</span
							>
						</span>
						<span class="shrink-0 tabular-nums text-ink-gray-9">{{
							inr(line.qty * line.rate)
						}}</span>
					</div>
				</section>
				<FormField v-if="isOrder" v-slot="{ id }" label="Delivery date">
					<input
						:id="id"
						v-model="deliveryDate"
						type="date"
						:min="today"
						class="field"
					/>
				</FormField>
				<FormField v-else v-slot="{ id }" label="Valid till">
					<input :id="id" v-model="validTill" type="date" class="field" />
				</FormField>
			</template>

			<div
				v-if="lines.length"
				class="flex items-baseline justify-between rounded-card bg-surface-gray-2 px-4 py-3"
			>
				<span class="text-base text-ink-gray-7">Total before tax</span>
				<span class="text-xl font-semibold tabular-nums text-ink-gray-9">{{
					inr(total)
				}}</span>
			</div>
			<p v-if="lines.length" class="-mt-2 text-sm text-ink-gray-5">
				GST is worked out by ERPNext when it is saved.
			</p>
		</PageBody>

		<footer class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base">
			<div class="page-frame">
				<div class="page-col page-col-sm flex flex-col gap-2 py-3">
					<p v-if="error" role="alert" class="text-center text-sm text-ink-red-7">
						{{ error }}
					</p>
					<p v-else-if="step === 2" class="text-center text-sm text-ink-gray-5">
						{{
							isOrder
								? "A draft waits for the office to check; a submitted order goes to ERPNext as it is."
								: "Submitting makes the Quotation in ERPNext; it can't be edited after."
						}}
					</p>
					<div class="flex gap-2">
						<Button
							v-if="isOrder && step === 2"
							size="lg"
							class="flex-1 btn-lg"
							:disabled="!linesReady || !deliveryDate"
							:loading="saving === 'draft'"
							@click="submit(false)"
						>
							Save draft
						</Button>
						<Button
							variant="solid"
							size="lg"
							class="flex-1 btn-lg"
							:disabled="
								(step === 0 && !party) ||
								(step >= 1 && !linesReady) ||
								(isOrder && step === 2 && !deliveryDate)
							"
							:loading="saving === 'submit'"
							@click="step === 2 ? submit(true) : (step += 1)"
						>
							{{
								[
									"Next: items",
									"Review",
									isOrder ? "Submit order" : "Submit quotation",
								][step]
							}}
						</Button>
					</div>
				</div>
			</div>
		</footer>
	</div>
</template>

<script setup>
import { Button } from "frappe-ui";
import { toast } from "@/utils/toast";
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import CustomerPicker from "@/components/CustomerPicker.vue";
import FormField from "@/components/FormField.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import ItemThumb from "@/components/ItemThumb.vue";
import PageBody from "@/components/PageBody.vue";
import { errorText, get, post } from "@/utils/api";
import { contextFrom } from "@/utils/context";
import { exactMoney, quantity } from "@/utils/format";

const STEPS = ["Customer", "Items", "Review"];
const route = useRoute();
const router = useRouter();
const isOrder = Boolean(route.meta.order);
// An order made against a submitted quotation: its customer, lines and rates are fixed.
const fromQuotation = isOrder ? String(route.query.quotation || "") : "";
const today = dayjs().format("YYYY-MM-DD");
const saving = ref("");
const error = ref("");
const party = ref(contextFrom(route));
const step = ref(party.value || fromQuotation ? 1 : 0);
const lines = ref([]);
const text = ref("");
const found = ref([]);
const validTill = ref(dayjs().add(15, "day").format("YYYY-MM-DD"));
const deliveryDate = ref(dayjs().add(7, "day").format("YYYY-MM-DD"));
let timer = null;

const maxStep = computed(() => (!party.value ? 0 : lines.value.length ? 2 : 1));
const subtitle = computed(() =>
	[party.value?.title, fromQuotation && `from ${fromQuotation}`, `step ${step.value + 1} of 3`]
		.filter(Boolean)
		.join(" · ")
);
// From a quotation a line can be left at 0 (not ordered now), but never above what is left.
const ordered = computed(() =>
	fromQuotation ? lines.value.filter((l) => Number(l.qty) > 0) : lines.value
);
const linesReady = computed(() =>
	fromQuotation
		? ordered.value.length > 0 &&
		  lines.value.every((l) => Number(l.qty) >= 0 && Number(l.qty) <= l.max)
		: lines.value.length > 0 && lines.value.every((l) => Number(l.qty) > 0)
);
const total = computed(() =>
	lines.value.reduce((sum, l) => sum + (Number(l.qty) || 0) * (Number(l.rate) || 0), 0)
);

const inr = exactMoney;
const short = (line) => Math.max(0, (Number(line.qty) || 0) - (line.available || 0));
const discount = (line) =>
	line.list_rate && line.rate < line.list_rate
		? Math.round(((line.list_rate - line.rate) / line.list_rate) * 1000) / 10
		: 0;
const step10 = (line) => (line.uom === "Nos" ? 1 : 10);
const capped = (line, qty) => (line.max != null ? Math.min(qty, line.max) : qty);

watch(text, (value) => {
	clearTimeout(timer);
	if (!value.trim()) {
		found.value = [];
		return;
	}
	timer = setTimeout(async () => {
		try {
			found.value = (
				await get("sales_one.api.stock.search_items", { text: value.trim() })
			).rows.slice(0, 8);
		} catch {
			found.value = [];
		}
	}, 250);
});

function add(item, qty = 0) {
	if (!lines.value.some((l) => l.item_code === item.name)) {
		lines.value.push({
			item_code: item.name,
			item_name: item.item_name || item.name,
			uom: item.stock_uom,
			available: item.available,
			list_rate: item.rate || 0,
			rate: item.rate || 0,
			qty,
		});
	}
	text.value = "";
	found.value = [];
}

async function submit(final) {
	saving.value = final ? "submit" : "draft";
	error.value = "";
	const items = fromQuotation
		? lines.value.map((l) => ({ quotation_item: l.quotation_item, qty: l.qty }))
		: lines.value.map((l) => ({ item_code: l.item_code, qty: l.qty, rate: l.rate }));
	try {
		let made;
		if (isOrder) {
			made = await post("sales_one.api.create.create_sales_order", {
				values: {
					...(fromQuotation ? { quotation: fromQuotation } : { party: party.value }),
					delivery_date: deliveryDate.value,
					items,
					submit: final,
				},
			});
			toast.success(final ? `${made.name} submitted` : `${made.name} saved as a draft`);
		} else {
			made = await post("sales_one.api.create.create_quotation", {
				values: { party: party.value, valid_till: validTill.value, items },
			});
			toast.success(`${made.name} submitted`);
		}
		// the new document's page links back to its customer, deal and quotation
		router.replace({
			name: made.doctype === "Sales Order" ? "Order" : "Quotation",
			params: { name: made.name },
		});
	} catch (e) {
		error.value = errorText(
			e,
			isOrder
				? "The order couldn't be saved. Try again."
				: "The quotation couldn't be submitted. Try again."
		);
	} finally {
		saving.value = "";
	}
}

// From a quotation: what is left to order on each line, at the quoted rate.
async function prefillFromQuotation() {
	try {
		const doc = await get("sales_one.api.create.get_document", {
			doctype: "Quotation",
			name: fromQuotation,
		});
		const customer = doc.links.find((l) => l.doctype === "Customer");
		party.value = customer
			? { doctype: "Customer", name: customer.name, title: customer.title }
			: { doctype: "Customer", name: "", title: doc.customer_name };
		if (doc.order_block) error.value = doc.order_block;
		lines.value = doc.lines
			.filter((l) => l.left_to_order > 0)
			.map((l) => ({
				quotation_item: l.name,
				item_code: l.item_code,
				item_name: l.item_name || l.item_code,
				uom: l.uom,
				rate: l.rate,
				list_rate: 0,
				max: l.left_to_order,
				qty: l.left_to_order,
			}));
	} catch (e) {
		error.value = errorText(e, "The quotation couldn't be loaded. Go back and try again.");
	}
}

// From Ask AI on Stock: the item asked about starts the list, with the asked quantity.
async function prefillItem(code, qty) {
	try {
		const found = await get("sales_one.api.stock.search_items", { text: code });
		const item = found.rows.find((row) => row.name === code);
		if (item) add(item, Number(qty) || 0);
	} catch {
		/* the rep adds the item by hand */
	}
}

// From a deal or lead: its products start the list, with their quantities.
async function prefill() {
	if (route.query.item) return prefillItem(String(route.query.item), route.query.qty);
	if (!party.value || !["CRM Deal", "CRM Lead"].includes(party.value.doctype)) return;
	try {
		const rows = await get("sales_one.api.create.get_record_lines", {
			doctype: party.value.doctype,
			name: party.value.name,
		});
		for (const row of rows) add(row, row.qty || 0);
	} catch {
		/* the rep adds the items by hand */
	}
}

if (fromQuotation) prefillFromQuotation();
else prefill();
</script>
