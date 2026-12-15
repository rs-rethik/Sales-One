<template>
	<PageBody
		title="Leads"
		:subtitle="subtitle"
		:create="{ to: { name: 'NewLead' }, label: 'New lead' }"
	>
		<div class="relative">
			<LucideSearch
				class="pointer-events-none absolute left-3.5 top-3.5 size-4 text-ink-gray-5"
				aria-hidden="true"
			/>
			<input
				v-model="text"
				type="search"
				class="field !pl-10"
				placeholder="Search by name, company or mobile"
				autocomplete="off"
				aria-label="Search leads"
			/>
		</div>
		<PillTabs v-model="view" :tabs="views" />

		<div v-if="loading && !rows.length" class="flex flex-col gap-2" aria-busy="true">
			<div
				v-for="n in 5"
				:key="n"
				class="h-16 animate-pulse rounded-card bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load()">Try again</Button>
		</div>
		<section v-else-if="!rows.length" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-7">
				{{
					text.trim()
						? `No lead matches “${text.trim()}”.`
						: view === "mine"
						? "You have no leads yet."
						: "No leads in your region or team yet."
				}}
			</p>
			<Button v-if="!text.trim()" variant="solid" @click="router.push({ name: 'NewLead' })">
				<template #prefix><LucidePlus class="size-4" /></template>
				New lead
			</Button>
		</section>

		<template v-else>
			<section class="panel flex flex-col">
				<router-link
					v-for="row in rows"
					:key="row.name"
					:to="{ name: 'Lead', params: { name: row.name } }"
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
				>
					<InitialsAvatar :name="row.lead_name || row.organization || row.name" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base font-medium text-ink-gray-9">{{
							row.lead_name || row.organization || row.name
						}}</span>
						<span class="truncate text-sm text-ink-gray-6">{{ lineOf(row) }}</span>
					</span>
					<span class="flex shrink-0 flex-col items-end gap-1">
						<span
							class="flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium"
							:class="toneOf(row.status)"
						>
							<span class="size-1.5 rounded-full" :class="dotOf(row.status)" />
							{{ row.status }}
						</span>
						<span class="text-xs text-ink-gray-5">{{
							dayjs(row.creation).format("D MMM")
						}}</span>
					</span>
				</router-link>
			</section>
			<Button v-if="more" class="self-center" :loading="loading" @click="load(rows.length)">
				Show more
			</Button>
		</template>
	</PageBody>
</template>

<script setup>
// The leads the salesperson reaches, newest first: their own, or all of their region or team.
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import { boot } from "@/boot";
import { errorText, get } from "@/utils/api";

const router = useRouter();
const views = [
	{ value: "mine", label: "My leads" },
	{ value: "all", label: "Region and team" },
];
// kept for the visit, so Back from a lead returns to the same list
const view = ref(sessionStorage.getItem("sales_one_leads_view") || "mine");
const text = ref("");
const rows = ref([]);
const stages = ref({});
const more = ref(false);
const loading = ref(false);
const error = ref("");
let timer = null;
let latest = 0;

const subtitle = computed(() => (view.value === "mine" ? boot.full_name : "Everyone you reach"));

function lineOf(row) {
	const parts = [row.organization !== row.lead_name && row.organization, row.mobile_no];
	if (view.value === "all" && row.owner_name) parts.push(row.owner_name);
	return parts.filter(Boolean).join(" · ") || row.name;
}

const TONES = {
	Won: ["bg-surface-green-2 text-ink-green-8", "bg-success"],
	Lost: ["bg-surface-red-2 text-ink-red-8", "bg-danger"],
	"On Hold": ["bg-surface-amber-2 text-ink-amber-8", "bg-warning"],
};
const DEFAULT_TONE = ["bg-brand-soft text-brand-ink", "bg-brand"];
const toneOf = (status) => (TONES[stages.value[status]] || DEFAULT_TONE)[0];
const dotOf = (status) => (TONES[stages.value[status]] || DEFAULT_TONE)[1];

async function load(start = 0) {
	const ticket = ++latest;
	loading.value = true;
	error.value = "";
	try {
		const result = await get("sales_one.api.pipeline.get_leads", {
			view: view.value,
			text: text.value.trim(),
			start,
		});
		if (ticket !== latest) return;
		rows.value = start ? [...rows.value, ...result.rows] : result.rows;
		more.value = result.more;
		stages.value = Object.fromEntries(result.stages.map((s) => [s.name, s.type]));
	} catch (e) {
		if (ticket === latest)
			error.value = errorText(e, "The leads couldn't be loaded. Try again.");
	} finally {
		if (ticket === latest) loading.value = false;
	}
}

watch(view, (value) => {
	sessionStorage.setItem("sales_one_leads_view", value);
	load();
});
watch(text, () => {
	clearTimeout(timer);
	timer = setTimeout(() => load(), 300);
});

load();
</script>
