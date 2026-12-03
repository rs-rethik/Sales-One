<template>
	<BottomSheet v-model="open" :title="sheetTitle" :subtitle="sheetSubtitle">
		<div class="flex flex-col gap-5 px-5 pb-5 pt-1">
			<div v-if="loading" class="flex flex-col gap-3" aria-busy="true">
				<div class="h-9 w-1/2 animate-pulse rounded-control bg-surface-gray-2" />
				<div class="h-2 animate-pulse rounded-pill bg-surface-gray-2" />
				<div class="h-28 animate-pulse rounded-field bg-surface-gray-2" />
			</div>
			<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>

			<template v-else-if="record">
				<!-- the figure that matters, and where it stands -->
				<div class="flex flex-col gap-3">
					<div class="flex items-center gap-3">
						<!-- a deal leads with its value; a lead has none, so only its status shows -->
						<p
							class="min-w-0 flex-1 truncate text-[2rem] font-bold leading-tight tracking-tight tabular-nums text-ink-gray-9"
						>
							<template v-if="isDeal">{{ valueText }}</template>
						</p>
						<span
							class="shrink-0 rounded-full bg-brand-soft px-2.5 py-1 text-sm font-semibold text-brand-ink"
							>{{ record.status }}</span
						>
					</div>
					<ol
						v-if="steps.length"
						class="grid gap-1.5"
						:style="{ gridTemplateColumns: `repeat(${steps.length}, minmax(0, 1fr))` }"
						aria-label="Stages"
					>
						<li
							v-for="(step, index) in steps"
							:key="step"
							class="flex min-w-0 flex-col gap-1.5"
						>
							<span
								class="h-1.5 rounded-pill"
								:class="index <= current ? 'bg-brand' : 'bg-surface-gray-3'"
							/>
							<span
								class="truncate text-xs"
								:class="
									index === current
										? 'font-semibold text-ink-gray-9'
										: 'text-ink-gray-5'
								"
								:aria-current="index === current ? 'step' : undefined"
								>{{ step }}</span
							>
						</li>
					</ol>
				</div>

				<dl
					v-if="facts.length"
					class="grid grid-cols-2 gap-x-4 gap-y-3 rounded-field bg-surface-gray-1 p-4"
				>
					<div v-for="fact in facts" :key="fact.label" class="min-w-0">
						<dt class="text-xs font-medium text-ink-gray-5">{{ fact.label }}</dt>
						<dd class="truncate text-base font-semibold text-ink-gray-9">
							{{ fact.value }}
						</dd>
					</div>
				</dl>

				<section class="flex flex-col gap-1">
					<h3 class="pb-1 text-sm font-semibold text-ink-gray-6">People</h3>
					<div v-if="contactName" class="flex items-center gap-3 py-1.5">
						<InitialsAvatar :name="contactName" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base font-medium text-ink-gray-9">{{
								contactName
							}}</span>
							<span class="truncate text-sm text-ink-gray-6">{{
								["Contact", record.organization].filter(Boolean).join(" · ")
							}}</span>
						</span>
						<a
							v-if="record.mobile_no"
							:href="`tel:${record.mobile_no}`"
							class="tap grid size-10 shrink-0 place-items-center rounded-full bg-surface-gray-2 text-ink-gray-8 hover:bg-surface-gray-3"
							:aria-label="`Call ${contactName}`"
						>
							<LucidePhone class="size-4" />
						</a>
					</div>
					<div
						v-for="person in record.people"
						:key="person.name"
						class="flex items-center gap-3 py-1.5"
					>
						<InitialsAvatar :name="person.full_name" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base font-medium text-ink-gray-9">{{
								person.full_name
							}}</span>
							<span class="text-sm text-ink-gray-6">{{
								person.is_owner ? "Owner" : "Also working on it"
							}}</span>
						</span>
					</div>
					<p
						v-if="!contactName && !record.people.length"
						class="text-base text-ink-gray-6"
					>
						Nobody is on it yet.
					</p>
				</section>

				<section class="flex flex-col gap-2">
					<h3 class="text-sm font-semibold text-ink-gray-6">Open follow-ups</h3>
					<ul v-if="record.tasks.length" class="flex flex-col gap-1.5">
						<li
							v-for="task in record.tasks"
							:key="task.name"
							class="flex items-center gap-3 rounded-field bg-surface-gray-1 px-3 py-2.5 text-base"
						>
							<LucideCircle class="size-4 shrink-0 text-ink-gray-4" />
							<span class="min-w-0 flex-1 truncate text-ink-gray-9">{{
								task.title
							}}</span>
							<span v-if="task.due_date" class="shrink-0 text-sm text-ink-gray-6">{{
								dueText(task.due_date)
							}}</span>
						</li>
					</ul>
					<p v-else class="text-base text-ink-gray-6">No open follow-ups.</p>
				</section>
			</template>
		</div>
		<template v-if="record" #footer>
			<div class="flex shrink-0 gap-2 border-t border-outline-gray-1 px-5 py-3">
				<a
					v-if="record.email"
					:href="`mailto:${record.email}`"
					class="flex h-11 items-center gap-2 rounded-pill bg-surface-gray-2 px-4 text-base font-medium text-ink-gray-9 hover:bg-surface-gray-3"
				>
					<LucideMail class="size-4" /> Email
				</a>
				<router-link
					:to="{ name: isDeal ? 'Deal' : 'Lead', params: { name: record.name } }"
					class="flex h-11 flex-1 items-center justify-center gap-2 rounded-pill bg-brand px-4 text-base font-semibold text-white hover:bg-surface-gray-9"
					@click="open = false"
				>
					Open {{ isDeal ? "deal" : "lead" }}
					<LucideArrowRight class="size-4" />
				</router-link>
			</div>
		</template>
	</BottomSheet>
</template>

<script setup>
// The quick view of a deal or lead, from a list: its value and stage, the key facts, who is on it and
// its open follow-ups, with a way into the full record.
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import { errorText, get } from "@/utils/api";
import { dueText, money } from "@/utils/format";

// v-model holds { doctype, name } of the record to show, or null.
const target = defineModel({ type: Object, default: null });
const props = defineProps({ currency: { type: String, default: "INR" } });

const record = ref(null);
const loading = ref(false);
const error = ref("");

const open = computed({
	get: () => !!target.value,
	set: (value) => !value && (target.value = null),
});

const isDeal = computed(() => (record.value?.doctype || target.value?.doctype) === "CRM Deal");
const sheetTitle = computed(() => record.value?.title || (isDeal.value ? "Deal" : "Lead"));
const sheetSubtitle = computed(() => {
	const r = record.value;
	if (!r) return "";
	return r.organization && r.organization !== r.title
		? r.organization
		: isDeal.value
		? "Deal"
		: "Lead";
});
const valueText = computed(() =>
	record.value.deal_value
		? money(record.value.deal_value, record.value.currency || props.currency)
		: "No value yet"
);
const contactName = computed(() => {
	const r = record.value;
	return r.lead_name && r.lead_name !== r.title ? r.lead_name : "";
});

// The selling steps up to won, and the record's place on them (the server works it out: every step
// is done once it's won, and none is lit for one that's lost or on hold).
const steps = computed(() => record.value.stages || []);
const current = computed(() => record.value.stage_index ?? -1);

const facts = computed(() => {
	const r = record.value;
	const list = [];
	if (isDeal.value) {
		list.push({
			label: "Closing",
			value: r.expected_closure_date
				? dayjs(r.expected_closure_date).format("D MMM YYYY")
				: "Not set",
		});
		list.push({ label: "Probability", value: r.probability ? `${r.probability}%` : "—" });
		if (r.deal_value && r.probability)
			list.push({
				label: "Weighted",
				value: money((r.deal_value * r.probability) / 100, r.currency || props.currency),
			});
	}
	if (r.source) list.push({ label: "Source", value: r.source });
	if (r.territory) list.push({ label: "Territory", value: r.territory });
	return list;
});

watch(target, async (value) => {
	if (!value) return;
	loading.value = true;
	error.value = "";
	record.value = null;
	try {
		record.value = await get("sales_one.api.today.get_record", value);
	} catch (e) {
		error.value = errorText(
			e,
			"This record couldn't be opened. It may have been removed, or you may not have access."
		);
	} finally {
		loading.value = false;
	}
});
</script>
