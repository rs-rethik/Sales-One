<template>
	<BottomSheet v-model="open" title="Choose customer" subtitle="For the new deal">
		<div class="flex flex-col gap-4 px-5 pb-5 pt-1">
			<div class="flex flex-col gap-1.5">
				<div class="relative">
					<LucideSearch
						class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-gray-5"
					/>
					<input
						ref="search"
						v-model="text"
						type="search"
						class="field !pl-10"
						placeholder="Name, mobile or GSTIN"
						aria-label="Search customers"
						autocomplete="off"
					/>
				</div>
				<p class="px-1 text-sm text-ink-gray-5">Search by name, mobile or GSTIN</p>
			</div>

			<template v-if="!text.trim() && recent.length">
				<SectionLabel label="Recent" />
				<div class="flex flex-wrap gap-2">
					<button
						v-for="row in recent"
						:key="row.name"
						type="button"
						class="tap min-h-9 rounded-full border border-outline-gray-2 bg-surface-base px-3.5 py-1.5 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
						@click="emit('pick', row)"
					>
						{{ row.customer_name }}
					</button>
				</div>
			</template>
			<p v-else-if="!text.trim() && !loading" class="px-1 text-base text-ink-gray-6">
				Type the customer's name, mobile number or GSTIN.
			</p>

			<template v-if="text.trim()">
				<div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
					<div
						v-for="n in 2"
						:key="n"
						class="h-16 animate-pulse rounded-card bg-surface-gray-2"
					/>
				</div>
				<template v-else>
					<SectionLabel v-if="rows.length" label="Matches" />
					<button
						v-for="row in rows"
						:key="row.name"
						type="button"
						class="panel flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="emit('pick', row)"
					>
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base font-medium text-ink-gray-9">{{
								row.customer_name
							}}</span>
							<span
								v-if="row.territory || row.gstin"
								class="truncate text-sm text-ink-gray-6"
								>{{ [row.territory, row.gstin].filter(Boolean).join(" · ") }}</span
							>
						</span>
						<span
							v-if="row.overdue > 0"
							class="shrink-0 rounded-full bg-surface-amber-2 px-2 py-px text-xs font-semibold text-ink-amber-8"
							>Overdue</span
						>
						<LucideChevronRight v-else class="size-4 shrink-0 text-ink-gray-5" />
					</button>
					<p v-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
					<p v-else-if="!rows.length" class="px-1 text-base text-ink-gray-6">
						No customer matches “{{ text.trim() }}”.
					</p>
					<!-- a customer not in ERPNext yet: the deal is saved with its name, and the
						customer is set up with the wizard after saving -->
					<button
						v-if="!exact"
						type="button"
						class="panel flex w-full items-center gap-3 border-dashed px-4 py-3 text-left text-base font-medium text-brand-ink hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="emit('new', text.trim())"
					>
						<LucidePlus class="size-4 shrink-0" />
						<span class="min-w-0 flex-1"
							>Add “{{ text.trim() }}” as a new customer</span
						>
					</button>
				</template>
			</template>
		</div>
	</BottomSheet>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import SectionLabel from "@/components/SectionLabel.vue";
import { errorText, get } from "@/utils/api";

// Pick the deal's customer: the user's recent ones, a search, or a new name (set up after saving).
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({ initialText: { type: String, default: "" } });
const emit = defineEmits(["pick", "new"]);

const text = ref("");
const recent = ref([]);
const rows = ref([]);
const loading = ref(false);
const error = ref("");
const search = ref(null);
let timer = null;
let asked = 0;

const exact = computed(() =>
	rows.value.some((row) => row.customer_name.toLowerCase() === text.value.trim().toLowerCase())
);

async function load(value) {
	const ask = ++asked;
	loading.value = true;
	error.value = "";
	try {
		const result = await get("sales_one.api.deal_capture.get_deal_customers", {
			text: value || undefined,
		});
		if (ask !== asked) return;
		if (value) rows.value = result.rows;
		else recent.value = result.recent;
	} catch (e) {
		if (ask === asked) error.value = errorText(e, "Customers couldn't be loaded. Try again.");
	} finally {
		if (ask === asked) loading.value = false;
	}
}

watch(text, (value) => {
	clearTimeout(timer);
	rows.value = [];
	if (!value.trim()) return;
	loading.value = true;
	timer = setTimeout(() => load(value.trim()), 250);
});

watch(open, async (value) => {
	if (!value) return;
	text.value = props.initialText;
	if (!recent.value.length) load("");
	await nextTick();
	search.value?.focus();
});
</script>
