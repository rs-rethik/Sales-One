<template>
	<PageBody back="Back" :back-to="{ name: 'Pipeline' }" :width="isRoomy ? 'full' : 'md'">
		<div v-if="loading && !record" class="flex flex-col gap-3" aria-busy="true">
			<div class="h-16 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-12 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-28 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-48 animate-pulse rounded-card bg-surface-gray-2" />
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<template v-else-if="record">
			<header class="-mb-1 flex flex-col gap-2">
				<div class="flex items-center gap-2.5">
					<InitialsAvatar :name="record.title" />
					<div class="flex min-w-0 flex-1 flex-col">
						<h1
							class="truncate text-title font-semibold leading-tight tracking-tight text-ink-gray-9"
						>
							{{ record.title }}
						</h1>
						<p class="truncate text-sm text-ink-gray-6">
							<template v-if="isRoomy">{{ record.name }} · </template>{{ headline }}
						</p>
					</div>
					<button
						type="button"
						class="flex h-10 shrink-0 items-center gap-1.5 rounded-full border border-outline-gray-3 bg-surface-base pl-3 pr-3.5 text-sm font-medium text-ink-gray-9 hover:bg-surface-gray-2 active:scale-[0.97] max-sm:hidden"
						@click="previewing = true"
					>
						<LucideEye class="size-4" /> Preview
					</button>
					<button
						v-if="!isRoomy"
						type="button"
						class="tap grid size-10 shrink-0 place-items-center rounded-full bg-brand text-white hover:bg-surface-gray-9 active:scale-[0.97]"
						aria-label="Actions: call, chat, email, visit, quote"
						title="Actions"
						@click="acting = true"
					>
						<LucideZap class="size-5" />
					</button>
				</div>
				<!-- the status and the people, each opening its own sheet, on one line under the name -->
				<div class="flex flex-wrap items-center gap-2">
					<component
						:is="record.can_edit ? 'button' : 'span'"
						:type="record.can_edit ? 'button' : undefined"
						class="chip"
						:class="[stageTone, record.can_edit && 'chip-action']"
						:aria-label="
							record.can_edit
								? `Status: ${record.status}. Change status`
								: `Status: ${record.status}`
						"
						@click="record.can_edit && (moving = true)"
					>
						<span class="size-2 shrink-0 rounded-full" :class="stageDot" />
						{{ record.status }}
						<LucideChevronDown v-if="record.can_edit" class="size-4 opacity-70" />
					</component>
					<component
						:is="record.can_reassign ? 'button' : 'span'"
						:type="record.can_reassign ? 'button' : undefined"
						class="chip bg-surface-gray-2 text-ink-gray-8"
						:class="record.can_reassign && 'chip-action'"
						:aria-label="
							record.can_reassign
								? `${peopleLabel}. Change who works on it`
								: peopleLabel
						"
						@click="record.can_reassign && (assigning = true)"
					>
						<InitialsAvatar
							v-if="record.people.length"
							:name="(owner || record.people[0]).full_name"
							size="xs"
						/>
						<LucideUserRound v-else class="size-4" />
						{{ peopleText }}
						<LucideChevronDown v-if="record.can_reassign" class="size-4 opacity-70" />
					</component>
					<!-- a phone: here, where its name fits -->
					<button
						type="button"
						class="chip chip-action border border-outline-gray-3 bg-surface-base text-ink-gray-9 sm:!hidden"
						@click="previewing = true"
					>
						<LucideEye class="size-4" /> Preview
					</button>
					<RecordActions v-if="isRoomy" :record="record" inline class="ml-auto" />
				</div>
			</header>

			<RecordPreview v-model="previewing" :record="record" />
			<StageSheet
				v-if="record.can_edit"
				v-model="moving"
				:doctype="doctype"
				:name="props.name"
				:status="record.status"
				:stages="record.stages"
				:reasons="record.lost_reasons"
				:has-deal="Boolean(record.deal)"
				:can-convert="canConvert"
				@moved="load"
				@convert="convertLead"
			/>
			<!-- a lead just made a deal, with no follow-up of its own to carry over: ask for the next one -->
			<FollowUpSheet
				v-model="askingFollowUp"
				:doctype="doctype"
				:name="props.name"
				title="What's next on this deal?"
				subtitle="Plan the next follow-up."
				@saved="load"
			/>
			<PeopleSheet
				v-if="record.can_reassign"
				v-model="assigning"
				:doctype="doctype"
				:name="props.name"
				:people="record.people"
				@saved="load"
			/>

			<RecordDesk
				v-if="isRoomy"
				:record="record"
				:details="details"
				:can-edit-details="Boolean(canEditDetails)"
				@products="productsDrawer.open()"
				@edit="editDetails"
				@people="assigning = true"
				@added="load"
			>
				<template #next>
					<RecordNext
						:record="record"
						:can-convert="canConvert"
						:converting="converting"
						@changed="load"
						@convert="convertLead()"
					/>
				</template>
			</RecordDesk>

			<PillTabs v-if="!isRoomy" v-model="tab" :tabs="tabs" />
			<template v-if="isRoomy" />
			<template v-else-if="tab === 'activity'">
				<OrderProgress v-if="record.orders?.length" :orders="record.orders" />
				<RecordNext
					:record="record"
					:can-convert="canConvert"
					:converting="converting"
					@changed="load"
					@convert="convertLead()"
				/>
				<section class="panel p-4">
					<TimeLine :record="record" />
				</section>
			</template>

			<section v-else-if="tab === 'details'" class="panel p-4">
				<div
					v-if="canEditDetails && !record.converted"
					class="mb-3 flex items-center gap-2"
				>
					<h2 class="flex-1 text-sm font-semibold text-ink-gray-8">
						{{ kind }} details
					</h2>
					<button
						type="button"
						class="tap flex items-center gap-1 rounded-control bg-brand-soft px-3 py-1.5 text-sm font-medium text-brand-ink active:opacity-80"
						:aria-label="`Edit the ${kind.toLowerCase()}'s details`"
						@click="editDetails"
					>
						<LucidePencil class="size-4" /> Edit
					</button>
				</div>
				<dl class="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2.5 text-base">
					<template v-for="item in details" :key="item.label">
						<dt class="text-ink-gray-6">{{ item.label }}</dt>
						<dd class="min-w-0 break-words text-ink-gray-9">{{ item.value }}</dd>
					</template>
				</dl>
				<p v-if="canEditDetails && record.converted" class="mt-4 text-sm text-ink-gray-6">
					This lead is a deal now, so its details can't be changed.
				</p>
			</section>

			<template v-else-if="tab === 'products'">
				<section class="panel flex flex-col">
					<p v-if="!record.products.length" class="px-4 py-4 text-base text-ink-gray-6">
						No products yet.
					</p>
					<!-- each product: its commercial name and amount, its item code, then quantity and rate -->
					<div
						v-for="(product, index) in record.products"
						:key="index"
						class="flex flex-col gap-1 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
					>
						<div class="flex items-start gap-3">
							<span
								class="min-w-0 flex-1 text-base font-medium leading-snug text-ink-gray-9"
								>{{ product.commercial_name || product.product_name }}</span
							>
							<span
								class="shrink-0 text-base font-semibold tabular-nums text-ink-gray-9"
								>{{
									product.amount
										? exactMoney(product.amount, record.currency)
										: "—"
								}}</span
							>
						</div>
						<span v-if="product.item_code" class="truncate text-sm text-ink-gray-6">{{
							product.item_code
						}}</span>
						<span class="text-sm tabular-nums text-ink-gray-7">
							Qty
							{{ product.qty ? quantity(product.qty, product.uom) : "not known" }}
							<span class="text-ink-gray-4" aria-hidden="true">·</span>
							Rate
							{{ product.rate ? exactMoney(product.rate, record.currency) : "—" }}
						</span>
					</div>
					<div
						v-if="record.products_total"
						class="flex items-center gap-3 border-t border-outline-gray-2 px-4 py-3"
					>
						<span class="flex-1 text-base font-medium text-ink-gray-8"
							>Total
							<span class="text-sm font-normal text-ink-gray-6"
								>(excl. tax)</span
							></span
						>
						<span
							class="shrink-0 text-right text-base font-bold tabular-nums text-ink-gray-9"
							>{{ exactMoney(record.products_total, record.currency) }}</span
						>
					</div>
				</section>
				<!-- change what they want after the record is made: the product picker, over this page -->
				<button
					v-if="record.can_edit"
					type="button"
					class="panel flex items-center gap-3 p-3 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
					@click="productsDrawer.open()"
				>
					<span
						class="grid size-10 shrink-0 place-items-center rounded-field bg-brand-soft"
					>
						<LucidePlus class="size-5 text-brand-ink" aria-hidden="true" />
					</span>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-base font-semibold text-ink-gray-9">{{
							record.products.length ? "Add or change products" : "Add products"
						}}</span>
						<span class="truncate text-sm text-ink-gray-6"
							>Search by fabric, colour or dia</span
						>
					</span>
					<LucideChevronRight
						class="size-5 shrink-0 text-ink-gray-5"
						aria-hidden="true"
					/>
				</button>
			</template>

			<section v-else-if="tab === 'quotes'" class="panel flex flex-col">
				<RecordQuotes :record="record" />
			</section>

			<section
				v-else
				class="panel flex flex-col overflow-clip [&>a:first-of-type]:border-t-0 [&>p]:pt-4"
			>
				<RecordFiles :record="record" @added="load" />
			</section>
			<!-- the product picker over this page, to change the products -->
			<RecordProducts
				v-if="record.can_edit"
				ref="productsDrawer"
				:doctype="doctype"
				:name="props.name"
				:title="record.title"
				:customer="record.customer || ''"
				:count="record.products.length"
				@saved="load"
			/>
			<!-- a phone: call, chat, visit, quote, order: one tap away in a sheet, so the page opens on its tabs -->
			<BottomSheet v-if="!isRoomy" v-model="acting" title="Actions" :subtitle="record.title">
				<RecordActions :record="record" @click="acting = false" />
			</BottomSheet>
		</template>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import { toast } from "@/utils/toast";
import dayjs from "dayjs";
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import BottomSheet from "@/components/BottomSheet.vue";
import FollowUpSheet from "@/components/FollowUpSheet.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import OrderProgress from "@/components/OrderProgress.vue";
import PeopleSheet from "@/components/PeopleSheet.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import RecordActions from "@/components/RecordActions.vue";
import RecordDesk from "@/components/RecordDesk.vue";
import RecordFiles from "@/components/RecordFiles.vue";
import RecordNext from "@/components/RecordNext.vue";
import RecordPreview from "@/components/RecordPreview.vue";
import RecordProducts from "@/components/RecordProducts.vue";
import StageSheet from "@/components/StageSheet.vue";
import RecordQuotes from "@/components/RecordQuotes.vue";
import TimeLine from "@/components/TimeLine.vue";
import { boot } from "@/boot";
import { isRoomy } from "@/desktop";
import { markRead, notes } from "@/notifications";
import { convertLead as convertTo, takeConverted } from "@/utils/convert";
import { errorText, get } from "@/utils/api";
import { exactMoney, money, quantity } from "@/utils/format";
import { useKept } from "@/utils/kept";

const props = defineProps({ name: { type: String, required: true } });
const route = useRoute();
const router = useRouter();
const doctype = route.meta.doctype;
const kind = doctype === "CRM Deal" ? "Deal" : "Lead";

const {
	data: record,
	loading,
	error,
	load: read,
} = useKept(
	`${doctype}:${props.name}`,
	() => get("sales_one.api.pipeline.get_record", { doctype, name: props.name }),
	`This ${kind.toLowerCase()} couldn't be opened. It may have been removed, or you may not have access.`
);
// Back from the edit form opens the tab it was opened from (editDetails)
const tab = ref(window.history.state?.tab || "activity");
const moving = ref(false);
const assigning = ref(false);
const converting = ref(false);
const acting = ref(false);
const previewing = ref(false);
const productsDrawer = ref(null);
const askingFollowUp = ref(false);

const stageType = computed(
	() => record.value?.stages.find((s) => s.name === record.value.status)?.type
);
// a lead not made into a deal yet, by someone who may edit it and make deals
const canConvert = computed(
	() =>
		doctype === "CRM Lead" &&
		record.value?.can_edit &&
		// CRM's own conversion takes it only from the owner or an assignee
		record.value.is_mine &&
		!record.value.deal &&
		boot.can_create?.["CRM Deal"] !== false
);
const stageTone = computed(
	() =>
		({
			Won: "bg-surface-green-2 text-ink-green-8",
			Lost: "bg-surface-red-2 text-ink-red-8",
			"On Hold": "bg-surface-amber-2 text-ink-amber-8",
		}[stageType.value] || "bg-brand-soft text-brand-ink")
);
const stageDot = computed(
	() =>
		({ Won: "bg-success", Lost: "bg-danger", "On Hold": "bg-warning" }[stageType.value] ||
		"bg-brand")
);
const owner = computed(() => record.value.people.find((p) => p.is_owner));
const peopleText = computed(() => {
	const people = record.value.people;
	if (!people.length) return "Unassigned";
	const first = (owner.value || people[0]).full_name;
	return people.length > 1 ? `${first} +${people.length - 1}` : first;
});
const peopleLabel = computed(() =>
	record.value.people.length
		? `Works on it: ${record.value.people.map((p) => p.full_name).join(", ")}`
		: "Nobody works on it yet"
);

const headline = computed(() => {
	const r = record.value;
	return (
		[
			r.deal_value && money(r.deal_value, r.currency),
			r.lead_name !== r.title && r.lead_name,
			doctype === "CRM Lead" && r.organization !== r.title && r.organization,
			// someone else's record, reached through my region or team: the people chip says whose
			!r.is_mine && r.territory,
		]
			.filter(Boolean)
			.join(" · ") || kind
	);
});

const fileCount = computed(
	() => (record.value?.files.length || 0) + (record.value?.more_in_chat || 0)
);
const tabs = computed(() => [
	{ value: "activity", label: "Activity" },
	{ value: "details", label: "Details" },
	{ value: "products", label: "Products", count: record.value?.products.length || undefined },
	{
		value: "quotes",
		label: doctype === "CRM Deal" ? "Quotes & orders" : "Quotes",
		count: record.value?.quotes.length || undefined,
	},
	{ value: "files", label: "Files", count: fileCount.value || undefined },
]);

const details = computed(() => {
	const r = record.value;
	return [
		{ label: "Organization", value: r.organization },
		{ label: "GSTIN", value: r.custom_gstin },
		{ label: "Contact", value: r.lead_name },
		// "N/A" is saved when no job title was typed (sales_one/capture.py)
		{ label: "Job title", value: r.job_title !== "N/A" && r.job_title },
		{ label: "Mobile", value: r.mobile_no },
		{ label: "Email", value: r.email },
		{ label: "Owner", value: r.owner_name },
		{ label: "Territory", value: r.territory },
		{ label: "Source", value: r.source },
		{ label: "Temperature", value: r.lead_temperature },
		{ label: "Industry", value: r.industry },
		{ label: "Value", value: r.deal_value && money(r.deal_value, r.currency) },
		{ label: "Probability", value: r.probability && `${r.probability}%` },
		{
			label: "Closing",
			value: r.expected_closure_date && dayjs(r.expected_closure_date).format("D MMM YYYY"),
		},
		{
			label: "Lost because",
			value: [r.lost_reason, r.lost_notes].filter(Boolean).join(": "),
		},
		{ label: "Created", value: dayjs(r.creation).format("D MMM YYYY") },
	].filter((item) => item.value);
});

const canEditDetails = computed(() => record.value?.can_edit);
function editDetails() {
	window.history.replaceState({ ...window.history.state, tab: tab.value }, "");
	router.push({
		name: doctype === "CRM Lead" ? "EditLead" : "EditDeal",
		params: { name: props.name },
	});
}

async function load() {
	if (!(await read())) return;
	if (notes.unread) markRead({ doctype, record: props.name });
	askAfterConversion();
}

// Opened from a lead's conversion (utils/convert.js): the lead's open follow-ups moved to the deal
// (sales_one/follow_ups.py); without any, the next one is asked for.
function askAfterConversion() {
	if (doctype !== "CRM Deal" || !takeConverted(props.name)) return;
	if (!record.value.next_task && record.value.can_edit) askingFollowUp.value = true;
}

// from the banner (a lead already at a Won status), or a Won status picked in the status sheet
async function convertLead(status = "") {
	converting.value = true;
	try {
		await convertTo(router, props.name, status);
	} catch (e) {
		toast.error(errorText(e, "The lead couldn't be converted. Try again."));
	} finally {
		converting.value = false;
	}
}

load();
</script>

<style scoped>
.chip {
	display: inline-flex;
	align-items: center;
	gap: 0.375rem;
	min-height: 2rem;
	border-radius: 9999px;
	padding: 0.25rem 0.75rem 0.25rem 0.625rem;
	font-size: 0.875rem;
	font-weight: 500;
	white-space: nowrap;
}
.chip-action {
	transition: filter var(--duration-fast) var(--ease-standard),
		transform var(--duration-fast) var(--ease-standard);
}
.chip-action:hover {
	filter: brightness(0.97);
}
.chip-action:active {
	transform: scale(0.97);
}
.chip-action:focus-visible {
	outline: none;
	box-shadow: var(--focus-ring);
}
</style>
