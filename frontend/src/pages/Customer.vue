<template>
	<PageBody back="Customers" :back-to="{ name: 'Customers' }">
		<div v-if="loading && !customer" class="flex flex-col gap-3" aria-busy="true">
			<div class="h-16 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-24 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-48 animate-pulse rounded-card bg-surface-gray-2" />
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<template v-else-if="customer">
			<header class="flex items-start gap-3">
				<InitialsAvatar :name="customer.customer_name" />
				<div class="flex min-w-0 flex-1 flex-col gap-0.5">
					<h1
						class="text-title font-semibold leading-tight tracking-tight text-ink-gray-9"
					>
						{{ customer.customer_name }}
					</h1>
					<p class="text-base text-ink-gray-6 [overflow-wrap:anywhere]">
						{{
							[customer.gstin, customer.city || customer.territory]
								.filter(Boolean)
								.join(" · ") || customer.customer_group
						}}
					</p>
				</div>
				<button
					type="button"
					class="tap mt-1 flex shrink-0 items-center gap-1 rounded-control px-2 py-1 text-sm text-ink-gray-6 hover:bg-surface-gray-2 active:bg-surface-gray-3"
					@click="
						openNew({
							doctype: 'Customer',
							name: customer.name,
							title: customer.customer_name,
						})
					"
				>
					<LucidePlus class="size-4" /> New
				</button>
			</header>

			<!-- ERPNext figures in plain words -->
			<div class="grid grid-cols-3 gap-2.5">
				<div class="rounded-card border border-outline-gray-1 bg-surface-base px-3 py-3">
					<p class="text-xl font-semibold tabular-nums tracking-tight text-ink-gray-9">
						{{ money(customer.sales_this_year, customer.currency) }}
					</p>
					<p class="text-sm text-ink-gray-6">Sales this year</p>
				</div>
				<div class="rounded-card border border-outline-gray-1 bg-surface-base px-3 py-3">
					<p
						class="text-xl font-semibold tabular-nums tracking-tight"
						:class="customer.overdue.count ? 'text-ink-red-7' : 'text-ink-gray-9'"
					>
						{{ money(customer.outstanding, customer.currency) }}
					</p>
					<p class="text-sm text-ink-gray-6">Outstanding</p>
				</div>
				<div class="rounded-card border border-outline-gray-1 bg-surface-base px-3 py-3">
					<p class="text-xl font-semibold tabular-nums tracking-tight text-ink-gray-9">
						{{ customer.pays_in_days === null ? "—" : `${customer.pays_in_days} d` }}
					</p>
					<p class="text-sm text-ink-gray-6">Pays in</p>
				</div>
			</div>

			<div v-if="customer.mobile_no || customer.email_id" class="flex flex-wrap gap-2">
				<a
					v-if="customer.mobile_no"
					:href="`tel:${customer.mobile_no}`"
					class="contact-btn"
				>
					<LucidePhone class="size-4" /> Call {{ customer.mobile_no }}
				</a>
				<a
					v-if="customer.email_id"
					:href="`mailto:${customer.email_id}`"
					class="contact-btn"
				>
					<LucideMail class="size-4" /> Email
				</a>
			</div>

			<PillTabs v-model="tab" :tabs="tabs" />

			<template v-if="tab === 'overview' || tab === 'dues'">
				<SectionCard
					title="Overdue invoices"
					:subtitle="
						customer.overdue.count
							? `${customer.overdue.count} invoice${
									customer.overdue.count > 1 ? 's' : ''
							  } · ${inr(customer.overdue.total)}`
							: 'Nothing overdue'
					"
				>
					<div
						v-for="invoice in customer.overdue.rows"
						:key="invoice.name"
						class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
					>
						<div class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{
								invoice.name
							}}</span>
							<span class="text-sm text-ink-gray-6"
								>Due {{ dayjs(invoice.due_date).format("D MMM") }}</span
							>
						</div>
						<div class="flex shrink-0 flex-col items-end">
							<span class="text-base font-medium tabular-nums text-ink-gray-9">{{
								inr(invoice.outstanding_amount)
							}}</span>
							<span class="text-sm text-ink-red-7"
								>{{ invoice.days_late }} days late</span
							>
						</div>
					</div>
					<div
						v-if="customer.overdue.count"
						class="flex gap-2 border-t border-outline-gray-1 px-4 py-3"
					>
						<Button disabled>Statement</Button>
						<Button disabled>Remind</Button>
						<span class="self-center text-sm text-ink-gray-5"
							>Sending on WhatsApp comes next.</span
						>
					</div>
				</SectionCard>
			</template>

			<template v-if="tab === 'overview' || tab === 'orders'">
				<SectionCard title="Open orders" :count="customer.orders.length">
					<p v-if="!customer.orders.length" class="px-4 pb-4 text-base text-ink-gray-6">
						No open orders.
					</p>
					<router-link
						v-for="order in customer.orders"
						:key="order.name"
						:to="{ name: 'Order', params: { name: order.name } }"
						class="flex flex-col gap-2 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
					>
						<div class="flex items-center gap-3">
							<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
								order.name
							}}</span>
							<span
								class="shrink-0 rounded-full px-2 py-0.5 text-xs font-medium"
								:class="orderTone(order)"
								>{{ orderLabel(order) }}</span
							>
						</div>
						<div class="h-1.5 overflow-hidden rounded-full bg-surface-gray-3">
							<div
								class="h-full rounded-full bg-surface-gray-10"
								:style="{ width: `${Math.min(order.per_delivered, 100)}%` }"
							/>
						</div>
						<p class="text-sm text-ink-gray-6">
							{{ Math.round(order.per_delivered) }}% delivered ·
							{{ money(order.grand_total, order.currency) }}
							<template v-if="order.delivery_date">
								· due {{ dayjs(order.delivery_date).format("D MMM") }}</template
							>
						</p>
					</router-link>
				</SectionCard>
			</template>

			<SectionCard
				v-if="tab === 'quotes'"
				title="Quotations"
				:count="customer.quotes.length"
			>
				<p v-if="!customer.quotes.length" class="px-4 pb-4 text-base text-ink-gray-6">
					No quotations yet.
				</p>
				<router-link
					v-for="quote in customer.quotes"
					:key="quote.name"
					:to="{ name: 'Quotation', params: { name: quote.name } }"
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
				>
					<div class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base text-ink-gray-9">{{ quote.name }}</span>
						<span class="text-sm text-ink-gray-6"
							>{{ docState(quote) }} ·
							{{ dayjs(quote.transaction_date).format("D MMM") }}</span
						>
					</div>
					<span class="shrink-0 text-base font-medium tabular-nums text-ink-gray-9">{{
						money(quote.grand_total, quote.currency)
					}}</span>
				</router-link>
			</SectionCard>

			<SectionCard v-if="tab === 'people'" title="People" :count="customer.people.length">
				<p v-if="!customer.people.length" class="px-4 pb-4 text-base text-ink-gray-6">
					No contacts saved.
				</p>
				<div
					v-for="person in customer.people"
					:key="person.name"
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
				>
					<InitialsAvatar :name="person.full_name" size="sm" />
					<div class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base text-ink-gray-9">{{
							person.full_name
						}}</span>
						<span class="truncate text-sm text-ink-gray-6">{{
							person.designation || person.email_id || ""
						}}</span>
					</div>
					<a
						v-if="person.mobile_no || person.phone"
						:href="`tel:${person.mobile_no || person.phone}`"
						class="grid size-9 shrink-0 place-items-center rounded-full bg-surface-gray-2 text-ink-gray-8 hover:bg-surface-gray-3"
						:aria-label="`Call ${person.full_name}`"
					>
						<LucidePhone class="size-4" />
					</a>
				</div>
			</SectionCard>

			<SectionCard v-if="tab === 'notes'" title="Notes" :count="customer.notes.length">
				<template v-if="canNote" #actions>
					<router-link
						:to="{
							name: 'NewNote',
							query: {
								doctype: 'Customer',
								name: customer.name,
								title: customer.customer_name,
							},
						}"
						class="tap flex items-center gap-1 rounded-control px-2 py-1 text-sm text-ink-gray-6 hover:bg-surface-gray-2 active:bg-surface-gray-3"
						aria-label="Add a note"
					>
						<LucidePlus class="size-4" /> Add
					</router-link>
				</template>
				<p v-if="!customer.notes.length" class="px-4 pb-4 text-base text-ink-gray-6">
					No notes yet.
				</p>
				<NoteCard v-for="note in customer.notes" :key="note.name" :note="note" show-by />
			</SectionCard>
		</template>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import NoteCard from "@/components/NoteCard.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import SectionCard from "@/components/SectionCard.vue";
import { boot } from "@/boot";
import { get } from "@/utils/api";
import { docState } from "@/utils/documents";
import { money, rupees } from "@/utils/format";
import { useKept } from "@/utils/kept";
import { openNew } from "@/ui";

const props = defineProps({ name: { type: String, required: true } });
const {
	data: customer,
	loading,
	error,
	load,
} = useKept(
	`customer:${props.name}`,
	() => get("sales_one.api.customers.get_customer", { name: props.name }),
	"This customer couldn't be opened. You may not have access."
);
const tab = ref("overview");
const canNote = boot.can_create?.["FCRM Note"] !== false;

const tabs = computed(() => [
	{ value: "overview", label: "Overview" },
	{ value: "orders", label: "Orders", count: customer.value?.orders.length || undefined },
	{ value: "quotes", label: "Quotes", count: customer.value?.quotes.length || undefined },
	{ value: "dues", label: "Dues", count: customer.value?.overdue.count || undefined },
	{ value: "people", label: "People", count: customer.value?.people.length || undefined },
	{ value: "notes", label: "Notes", count: customer.value?.notes.length || undefined },
]);

const inr = rupees;

function late(order) {
	return (
		order.delivery_date &&
		dayjs(order.delivery_date).isBefore(dayjs(), "day") &&
		order.per_delivered < 100
	);
}
const orderLabel = (order) =>
	late(order) ? "Late" : order.status === "On Hold" ? "On hold" : "On track";
const orderTone = (order) =>
	late(order)
		? "bg-surface-red-2 text-ink-red-8"
		: order.status === "On Hold"
		? "bg-surface-amber-2 text-ink-amber-8"
		: "bg-surface-green-2 text-ink-green-8";

load();
</script>

<style scoped>
.contact-btn {
	display: inline-flex;
	align-items: center;
	gap: 0.375rem;
	min-height: var(--tap-min);
	border-radius: var(--radius-field);
	background: var(--surface-gray-2);
	transition: background-color var(--duration-fast) var(--ease-standard);
	padding: 0.5rem 0.875rem;
	font-size: 0.9375rem;
	font-weight: 500;
	color: var(--ink-gray-9);
}
.contact-btn:hover {
	background: var(--surface-gray-3);
}
.contact-btn:active {
	background: var(--surface-gray-4);
}
</style>
