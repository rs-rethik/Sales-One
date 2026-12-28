<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			:title="doc?.name || name"
			:overline="isOrder ? 'Sales order' : 'Quotation'"
			:subtitle="subtitle"
			back="Back"
			:back-to="{ name: 'Quotes' }"
			:width="isDesktop ? 'lg' : 'sm'"
		>
			<SkeletonRows v-if="loading && !doc" :avatar="false" :rows="4" />
			<div v-else-if="error && !doc" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ error }}</p>
				<Button @click="load">Try again</Button>
			</div>

			<!-- on a laptop the document as it prints sits beside its details -->
			<div
				v-else-if="doc"
				class="flex flex-col gap-4 lg:grid lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] lg:items-start"
			>
				<div class="flex min-w-0 flex-col gap-4">
					<div class="flex flex-wrap items-center gap-2">
						<span
							class="rounded-full px-2.5 py-1 text-sm font-medium"
							:class="stateTone"
							>{{ docState(doc) }}</span
						>
						<span class="text-sm text-ink-gray-6">{{ dateLine }}</span>
					</div>

					<section class="panel flex flex-col">
						<div
							v-for="line in doc.lines"
							:key="line.name"
							class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
						>
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="truncate text-base text-ink-gray-9">{{
									line.item_name
								}}</span>
								<span class="text-sm text-ink-gray-6">
									{{ quantity(line.qty, line.uom) }} ×
									{{ exactMoney(line.rate, doc.currency) }}
									<template v-if="!isOrder && line.left_to_order < line.qty">
										· {{ quantity(line.left_to_order, line.uom) }} left to
										order</template
									>
									<template v-if="isOrder && line.delivered_qty">
										·
										{{ quantity(line.delivered_qty, line.uom) }}
										delivered</template
									>
								</span>
							</span>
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
							<div class="flex justify-between text-base text-ink-gray-7">
								<dt>Tax</dt>
								<dd class="tabular-nums">
									{{ exactMoney(doc.taxes, doc.currency) }}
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

					<SectionCard title="Linked to" :count="doc.links.length">
						<p v-if="!doc.links.length" class="px-4 pb-4 text-base text-ink-gray-6">
							Nothing you can open is linked to it.
						</p>
						<router-link
							v-for="link in doc.links"
							:key="`${link.doctype}:${link.name}`"
							:to="routeOf(link)"
							class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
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
							<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" />
						</router-link>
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
				<PrintPreview
					:key="doc.name"
					:doctype="doctype"
					:name="doc.name"
					:print="doc.print"
				/>
			</div>
		</PageBody>

		<footer
			v-if="doc && !isOrder"
			class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base"
		>
			<div class="page-frame">
				<div
					class="page-col flex flex-col gap-2 py-3 lg:flex-row lg:items-center lg:justify-end lg:gap-4"
					:class="!isDesktop && 'page-col-sm'"
				>
					<p class="text-center text-sm text-ink-gray-5">
						{{
							doc.order_block ||
							"The order keeps the quoted rates and links back to this quotation."
						}}
					</p>
					<Button
						variant="solid"
						size="lg"
						class="btn-lg"
						:disabled="Boolean(doc.order_block)"
						@click="router.push({ name: 'NewOrder', query: { quotation: doc.name } })"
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
import { useRoute, useRouter } from "vue-router";
import PageBody from "@/components/PageBody.vue";
import PrintPreview from "@/components/PrintPreview.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import SectionCard from "@/components/SectionCard.vue";
import { isDesktop } from "@/desktop";
import { errorText, get } from "@/utils/api";
import { docState } from "@/utils/documents";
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

function linkLine(link) {
	if (link.doctype === "Customer") return "Customer";
	if (link.doctype === "CRM Deal") return `Deal · ${link.name}`;
	return `${link.doctype === "Quotation" ? "Quotation" : "Order"} · ${docState(link)}`;
}

const subtitle = computed(() => doc.value?.customer_name || "");
const dateLine = computed(() => {
	const d = doc.value;
	const parts = [`Made ${dayjs(d.transaction_date).format("D MMM YYYY")}`];
	if (d.valid_till) parts.push(`valid till ${dayjs(d.valid_till).format("D MMM")}`);
	if (d.delivery_date) parts.push(`deliver by ${dayjs(d.delivery_date).format("D MMM")}`);
	if (isOrder && d.docstatus === 1) parts.push(`${Math.round(d.per_delivered || 0)}% delivered`);
	return parts.join(" · ");
});
const stateTone = computed(() => {
	const status = doc.value.docstatus === 0 ? "Draft" : doc.value.status;
	if (["Ordered", "Completed"].includes(status)) return "bg-surface-green-2 text-ink-green-8";
	if (["Lost", "Expired", "Cancelled", "Closed"].includes(status))
		return "bg-surface-red-2 text-ink-red-8";
	if (["Draft", "On Hold"].includes(status)) return "bg-surface-amber-2 text-ink-amber-8";
	return "bg-surface-gray-2 text-ink-gray-8";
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

watch(
	() => props.name,
	() => {
		doc.value = null;
		load();
	},
	{ immediate: true }
);
</script>
