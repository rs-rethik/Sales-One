<template>
	<!-- a lead, to read: the first release saves leads but doesn't change them here -->
	<PageBody>
		<!-- no tab bar in the first release: the way back to the form is here -->
		<button
			type="button"
			class="tap -mb-2 -ml-1 flex items-center gap-1 self-start rounded-control px-1 py-0.5 text-sm text-ink-gray-6 hover:text-ink-gray-9"
			@click="goBack(router, { name: 'NewLead' })"
		>
			<LucideChevronLeft class="size-4" /> New lead
		</button>
		<div v-if="loading && !record" class="flex flex-col gap-3" aria-busy="true">
			<div class="h-16 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-12 animate-pulse rounded-card bg-surface-gray-2" />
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
						<p class="truncate text-sm text-ink-gray-6">{{ headline }}</p>
					</div>
					<a
						v-if="record.mobile_no"
						:href="`tel:${record.mobile_no}`"
						class="tap grid size-10 shrink-0 place-items-center rounded-full bg-brand text-white hover:bg-surface-gray-9 active:scale-[0.97]"
						:aria-label="`Call ${record.mobile_no}`"
						title="Call"
					>
						<LucidePhone class="size-5" />
					</a>
				</div>
				<!-- the status and the people on one line under the name -->
				<div class="flex flex-wrap items-center gap-2">
					<span class="chip" :class="stageTone" :aria-label="`Status: ${record.status}`">
						<span class="size-2 shrink-0 rounded-full" :class="stageDot" />
						{{ record.status }}
					</span>
					<span class="chip bg-surface-gray-2 text-ink-gray-8" :aria-label="peopleLabel">
						<InitialsAvatar
							v-if="record.people.length"
							:name="(owner || record.people[0]).full_name"
							size="xs"
						/>
						<LucideUserRound v-else class="size-4" />
						{{ peopleText }}
					</span>
				</div>
			</header>

			<PillTabs v-model="tab" :tabs="tabs" />

			<section v-if="tab === 'activity'" class="panel p-4">
				<TimeLine :items="record.timeline" />
			</section>

			<section v-else-if="tab === 'details'" class="panel p-4">
				<dl class="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2.5 text-base">
					<template v-for="item in details" :key="item.label">
						<dt class="text-ink-gray-6">{{ item.label }}</dt>
						<dd class="min-w-0 break-words text-ink-gray-9">{{ item.value }}</dd>
					</template>
				</dl>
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
			</template>

			<section v-else class="panel flex flex-col">
				<p v-if="!record.files.length" class="px-4 py-4 text-base text-ink-gray-6">
					No files yet.
				</p>
				<a
					v-for="file in record.files"
					:key="file.name"
					:href="file.file_url"
					target="_blank"
					rel="noopener"
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
				>
					<LucidePaperclip class="size-5 shrink-0 text-ink-gray-5" />
					<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
						file.file_name
					}}</span>
					<span class="shrink-0 text-sm text-ink-gray-6">{{
						dayjs(file.creation).format("D MMM")
					}}</span>
				</a>
			</section>
		</template>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import TimeLine from "@/components/TimeLine.vue";
import { errorText, get } from "@/utils/api";
import { goBack } from "@/utils/back";
import { exactMoney, quantity } from "@/utils/format";

const props = defineProps({ name: { type: String, required: true } });
const route = useRoute();
const router = useRouter();
const doctype = route.meta.doctype;

const record = ref(null);
const loading = ref(false);
const error = ref("");
const tab = ref("activity");

const stageType = computed(
	() => record.value?.stages.find((s) => s.name === record.value.status)?.type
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
			r.lead_name !== r.title && r.lead_name,
			r.organization !== r.title && r.organization,
			// someone else's lead, reached through my region or team: the people chip says whose
			!r.is_mine && r.territory,
		]
			.filter(Boolean)
			.join(" · ") || "Lead"
	);
});

const tabs = computed(() => [
	{ value: "activity", label: "Activity" },
	{ value: "details", label: "Details" },
	{ value: "products", label: "Products", count: record.value?.products.length || undefined },
	{ value: "files", label: "Files", count: record.value?.files.length || undefined },
]);

const details = computed(() => {
	const r = record.value;
	return [
		{ label: "Organization", value: r.organization },
		{ label: "Contact", value: r.lead_name },
		{ label: "Mobile", value: r.mobile_no },
		{ label: "Email", value: r.email },
		{ label: "Owner", value: r.owner_name },
		{ label: "Territory", value: r.territory },
		{ label: "Source", value: r.source },
		{ label: "Industry", value: r.industry },
		{
			label: "Lost because",
			value: [r.lost_reason, r.lost_notes].filter(Boolean).join(": "),
		},
		{ label: "Created", value: dayjs(r.creation).format("D MMM YYYY") },
	].filter((item) => item.value);
});

async function load() {
	loading.value = true;
	error.value = "";
	try {
		record.value = await get("sales_one.api.pipeline.get_record", {
			doctype,
			name: props.name,
		});
	} catch (e) {
		error.value = errorText(
			e,
			"This lead couldn't be opened. It may have been removed, or you may not have access."
		);
	} finally {
		loading.value = false;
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
</style>
