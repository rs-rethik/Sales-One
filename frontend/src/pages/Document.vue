<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			:title="doc?.name || name"
			:overline="isOrder ? 'Sales order' : 'Quotation'"
			:subtitle="subtitle"
			back="Back"
			:back-to="{ name: 'Quotes' }"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<template v-if="doc" #badge><StatusBadge :badge="docBadge(doc)" large /></template>
			<template v-if="doc" #actions>
				<Button
					v-if="doc.locked === ''"
					size="lg"
					class="btn-lg"
					@click="router.push({ name: 'EditOrder', params: { name: doc.name } })"
				>
					<template #prefix><LucidePencil class="size-4" /></template>
					Edit
				</Button>
				<Button size="lg" class="btn-lg" @click="printOpen = true">
					<template #prefix><LucidePrinter class="size-4" /></template>
					Print preview
				</Button>
			</template>
			<SkeletonRows v-if="loading && !doc" :avatar="false" :rows="4" />
			<div v-else-if="error && !doc" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ error }}</p>
				<Button @click="load">Try again</Button>
			</div>

			<!-- on a laptop its items, with the rest beside them -->
			<div
				v-else-if="doc"
				class="flex flex-col gap-4 lg:grid lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] lg:items-start"
			>
				<div class="flex min-w-0 flex-col gap-4">
					<p v-if="!isOrder" class="text-sm text-ink-gray-6">{{ dateLine }}</p>

					<p v-if="doc.locked" class="flex items-start gap-1.5 text-sm text-ink-gray-6">
						<LucideLock class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
						{{ doc.locked }}
					</p>
					<OrderFlow
						v-if="doc.flow?.state"
						:name="doc.name"
						:flow="doc.flow"
						:cancelled="doc.docstatus === 2"
						@moved="moved"
					/>
					<OrderProgress v-if="doc.progress" :orders="[doc.progress]" own />

					<section class="panel flex flex-col">
						<div
							v-for="line in doc.lines"
							:key="line.name"
							class="flex items-start gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
						>
							<ItemText :item="line" class="flex-1">
								<span class="mt-0.5 text-sm text-ink-gray-7">
									{{ quantity(line.qty, line.uom) }} ×
									{{ exactMoney(line.rate, doc.currency) }}
									<template v-if="!isOrder && line.left_to_order < line.qty">
										· {{ quantity(line.left_to_order, line.uom) }} left to
										order</template
									>
								</span>
								<OrderLine
									v-if="isOrder"
									:line="line"
									:order-date="doc.delivery_date"
									:delivered="deliveredOf[line.name]"
								/>
							</ItemText>
							<span class="shrink-0 tabular-nums text-ink-gray-9">{{
								exactMoney(line.amount, doc.currency)
							}}</span>
						</div>
						<dl class="flex flex-col gap-1 border-t border-outline-gray-2 px-4 py-3">
							<div class="flex justify-between text-base text-ink-gray-7">
								<dt>Before tax</dt>
								<dd class="tabular-nums">
									{{ exactMoney(doc.net_total, doc.currency) }}
								</dd>
							</div>
							<div
								v-for="tax in taxLines"
								:key="tax.label"
								class="flex justify-between text-base text-ink-gray-7"
							>
								<dt>{{ tax.label }}</dt>
								<dd class="tabular-nums">
									{{ exactMoney(tax.amount, doc.currency) }}
								</dd>
							</div>
							<div
								class="flex justify-between pt-1 text-lg font-semibold text-ink-gray-9"
							>
								<dt>Total</dt>
								<dd class="tabular-nums">
									{{ exactMoney(doc.grand_total, doc.currency) }}
								</dd>
							</div>
						</dl>
					</section>
					<OrderActivity v-if="doc.flow" :key="doc.name" :history="doc.flow.history" />
				</div>
				<div class="flex min-w-0 flex-col gap-4">
					<OrderDetails
						v-if="doc.details"
						:details="doc.details"
						:currency="doc.currency"
					/>

					<SectionCard title="Linked to" :count="doc.links.length">
						<p v-if="!doc.links.length" class="px-4 pb-4 text-base text-ink-gray-6">
							Nothing you can open is linked to it.
						</p>
						<!-- an invoice opens over the page: only what it delivered of this order -->
						<component
							:is="link.doctype === 'Sales Invoice' ? 'button' : RouterLink"
							v-for="link in shownLinks"
							:key="`${link.doctype}:${link.name}`"
							v-bind="
								link.doctype === 'Sales Invoice'
									? { type: 'button', onClick: () => openInvoice(link) }
									: { to: routeOf(link) }
							"
							class="flex items-center text-left gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
						>
							<LucideBuilding2
								v-if="link.doctype === 'Customer'"
								class="size-5 shrink-0 text-ink-gray-5"
							/>
							<LucideHandshake
								v-else-if="link.doctype === 'CRM Deal'"
								class="size-5 shrink-0 text-ink-gray-5"
							/>
							<LucideFileText
								v-else-if="link.doctype === 'Quotation'"
								class="size-5 shrink-0 text-ink-gray-5"
							/>
							<LucideReceiptText
								v-else-if="link.doctype === 'Sales Invoice'"
								class="size-5 shrink-0 text-ink-gray-5"
							/>
							<LucideShoppingCart v-else class="size-5 shrink-0 text-ink-gray-5" />
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="truncate text-base text-ink-gray-9">{{
									link.title
								}}</span>
								<span class="truncate text-sm text-ink-gray-6">{{
									linkLine(link)
								}}</span>
							</span>
							<span
								v-if="link.grand_total != null"
								class="shrink-0 tabular-nums text-ink-gray-9"
								>{{ money(link.grand_total, link.currency) }}</span
							>
							<span
								v-else-if="link.quantities && link.kind !== 'price'"
								class="shrink-0 text-right tabular-nums text-ink-gray-9"
								>{{ quantities(link.quantities) }}</span
							>
							<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" />
						</component>
						<button
							v-if="shownLinks.length < doc.links.length"
							type="button"
							class="tap min-h-11 border-t border-outline-gray-1 px-4 text-left text-sm font-medium text-brand-ink hover:bg-surface-gray-1"
							@click="allLinks = true"
						>
							Show {{ doc.links.length - shownLinks.length }} more invoices
						</button>
					</SectionCard>

					<a
						:href="doc.desk_url"
						target="_blank"
						rel="noopener"
						class="tap flex items-center gap-2 self-start text-sm text-ink-gray-6 hover:text-ink-gray-9"
					>
						<LucideExternalLink class="size-4" /> Open in ERPNext
					</a>
				</div>
			</div>
		</PageBody>
		<SidePanel v-if="doc" v-model="printOpen" :title="doc.name">
			<PrintPreview :key="doc.name" :doctype="doctype" :name="doc.name" :print="doc.print" />
		</SidePanel>
		<InvoiceSheet v-if="isOrder" v-model="invoiceOpen" :order="name" :invoice="invoice" />

		<footer
			v-if="doc && canOrder"
			class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base"
		>
			<div class="page-frame">
				<div
					class="page-col flex flex-col gap-2 py-3 md:flex-row md:items-center md:justify-end md:gap-4"
					:class="!isRoomy && 'page-col-sm'"
				>
					<p class="text-center text-sm text-ink-gray-5">
						{{
							deal
								? "The order is made from the deal, with its items and rates."
								: "A sales order is made from a deal, and this quotation has none."
						}}
					</p>
					<Button
						v-if="deal"
						variant="solid"
						size="lg"
						class="btn-lg"
						@click="router.push({ name: 'NewOrder', query: deal })"
					>
						<template #prefix><LucideShoppingCart class="size-4" /></template>
						Make sales order
					</Button>
				</div>
			</div>
		</footer>
	</div>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import InvoiceSheet from "@/components/InvoiceSheet.vue";
import ItemText from "@/components/ItemText.vue";
import OrderActivity from "@/components/OrderActivity.vue";
import OrderDetails from "@/components/OrderDetails.vue";
import OrderFlow from "@/components/OrderFlow.vue";
import OrderLine from "@/components/OrderLine.vue";
import OrderProgress from "@/components/OrderProgress.vue";
import PageBody from "@/components/PageBody.vue";
import PrintPreview from "@/components/PrintPreview.vue";
import SidePanel from "@/components/SidePanel.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import SectionCard from "@/components/SectionCard.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { boot } from "@/boot";
import { isRoomy } from "@/desktop";
import { refreshCounts } from "@/ui";
import { errorText, get } from "@/utils/api";
import { docBadge, docState, invoiceKind, quantities } from "@/utils/documents";
import { exactMoney, money, quantity } from "@/utils/format";

const props = defineProps({ name: { type: String, required: true } });
const route = useRoute();
const router = useRouter();
const doctype = route.meta.doctype;
const isOrder = doctype === "Sales Order";
const doc = ref(null);
const loading = ref(false);
const error = ref("");

const LINK_ROUTES = {
	Customer: "Customer",
	"CRM Deal": "Deal",
	Quotation: "Quotation",
	"Sales Order": "Order",
};
const routeOf = (link) => ({ name: LINK_ROUTES[link.doctype], params: { name: link.name } });

// an order can have dozens of invoices, listed last and newest first
const FIRST_INVOICES = 5;
const allLinks = ref(false);
const shownLinks = computed(() => {
	const links = doc.value.links;
	const others = links.filter((link) => link.doctype !== "Sales Invoice").length;
	return allLinks.value ? links : links.slice(0, others + FIRST_INVOICES);
});
const printOpen = ref(false);
// what was delivered of each of the order's lines
const deliveredOf = computed(() =>
	Object.fromEntries((doc.value.progress?.lines || []).map((line) => [line.name, line]))
);
const taxLines = computed(() =>
	doc.value.tax_lines.length ? doc.value.tax_lines : [{ label: "Tax", amount: doc.value.taxes }]
);
const invoice = ref("");
const invoiceOpen = ref(false);
function openInvoice(link) {
	invoice.value = link.name;
	invoiceOpen.value = true;
}

// a quotation leads to an order through its deal
const canOrder = computed(
	() => !isOrder && doc.value.docstatus === 1 && boot.can_create?.["Sales Order"] !== false
);
const deal = computed(() => {
	const link = doc.value.links.find((row) => row.doctype === "CRM Deal");
	return link && { doctype: link.doctype, name: link.name, title: link.title };
});

function linkLine(link) {
	if (link.doctype === "Customer") return "Customer";
	if (link.doctype === "CRM Deal") return `Deal · ${link.name}`;
	if (link.doctype === "Sales Invoice")
		return `${invoiceKind(link)} · ${dayjs(link.posting_date).format(
			"D MMM YYYY"
		)} · ${docState(link)}`;
	return `${link.doctype === "Quotation" ? "Quotation" : "Order"} · ${docState(link)}`;
}

const subtitle = computed(() => doc.value?.customer_name || "");
const dateLine = computed(() => {
	const d = doc.value;
	const parts = [`Made ${dayjs(d.transaction_date).format("D MMM YYYY")}`];
	if (d.valid_till) parts.push(`valid till ${dayjs(d.valid_till).format("D MMM")}`);
	return parts.join(" · ");
});

async function load() {
	loading.value = true;
	error.value = "";
	try {
		doc.value = await get("sales_one.api.create.get_document", { doctype, name: props.name });
	} catch (e) {
		error.value = errorText(e, "This document couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
}

function moved() {
	load();
	// one order less waits for the user
	refreshCounts().catch(() => {});
}

watch(
	() => props.name,
	() => {
		doc.value = null;
		allLinks.value = false;
		invoiceOpen.value = false;
		printOpen.value = false;
		load();
	},
	{ immediate: true }
);
</script>
