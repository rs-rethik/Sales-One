<template>
	<PageBody hero>
		<template #hero>
			<header class="flex items-center gap-3.5">
				<span class="rounded-full ring-2 ring-[color:var(--outline-gray-3)]">
					<Avatar :label="boot.full_name" :image="boot.user_image" size="3xl" />
				</span>
				<div class="flex min-w-0 flex-1 flex-col gap-0.5">
					<h1
						class="truncate text-[1.625rem] font-bold leading-tight tracking-tight text-ink-gray-9"
					>
						{{ boot.full_name }}
					</h1>
					<p class="truncate text-base text-ink-gray-6">
						{{ data?.designation || (boot.is_manager ? "Sales manager" : "Sales") }}
					</p>
				</div>
			</header>
			<StatTiles v-if="data" :tiles="tiles" :columns="3" :interactive="false" />
			<div v-else-if="loading" class="grid grid-cols-3 gap-2" aria-busy="true">
				<div
					v-for="n in 3"
					:key="n"
					class="h-[76px] animate-pulse rounded-field bg-surface-gray-2"
				/>
			</div>
		</template>

		<div v-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<template v-else-if="data">
			<!-- HRMS: hidden when HRMS or the user's Employee record is missing -->
			<template v-if="data.has_hrms">
				<SectionCard
					v-if="data.expenses"
					id="expenses"
					title="Expenses"
					:subtitle="`This month · ${inr(data.expenses.total)}`"
				>
					<template #actions>
						<Button size="sm" class="tap" @click="router.push({ name: 'NewExpense' })">
							<template #prefix><LucidePlus class="size-4" /></template>
							Add
						</Button>
					</template>
					<p
						v-if="!data.expenses.rows.length"
						class="px-4 pb-4 text-base text-ink-gray-6"
					>
						No expenses this month.
					</p>
					<ClaimRow
						v-for="row in data.expenses.rows"
						:key="row.name"
						:row="row"
						@open="openClaim"
					/>
					<router-link
						:to="{ name: 'Claims' }"
						class="flex items-center gap-2 border-t border-outline-gray-1 px-4 py-3 text-base font-medium text-brand-ink hover:bg-surface-gray-1 active:bg-surface-gray-2"
					>
						<span class="flex-1">All my claims</span>
						<LucideChevronRight class="size-4 shrink-0" aria-hidden="true" />
					</router-link>
				</SectionCard>
				<ClaimSheet v-model="viewing" :name="picked" />

				<SectionCard
					v-if="data.leave"
					title="Leave"
					:subtitle="`${data.leave.remaining} days left`"
				>
					<p v-if="!data.leave.types.length" class="px-4 pb-4 text-base text-ink-gray-6">
						No leave allocated yet.
					</p>
					<div
						v-for="row in data.leave.types"
						:key="row.leave_type"
						class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5"
					>
						<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
							row.leave_type
						}}</span>
						<span class="shrink-0 text-sm tabular-nums text-ink-gray-7"
							>{{ row.remaining_leaves }} of {{ row.total_leaves }}</span
						>
					</div>
				</SectionCard>

				<p
					v-if="!data.employee"
					class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
				>
					Expenses and leave show here once HR links your user to your employee record.
				</p>
			</template>
		</template>

		<router-link
			:to="{ name: 'Profile' }"
			class="panel flex items-center gap-3 px-4 py-3 hover:bg-surface-gray-1 active:bg-surface-gray-2"
		>
			<span
				class="grid size-9 place-items-center rounded-field bg-surface-gray-2 text-ink-gray-7"
			>
				<LucideUserRound class="size-5" />
			</span>
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="text-base text-ink-gray-9">Profile and security</span>
				<span class="truncate text-sm text-ink-gray-6">Fingerprint login, password</span>
			</span>
			<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" />
		</router-link>

		<router-link
			:to="{ name: 'NotificationSettings' }"
			class="panel flex items-center gap-3 px-4 py-3 hover:bg-surface-gray-1 active:bg-surface-gray-2"
		>
			<span
				class="grid size-9 place-items-center rounded-field bg-surface-gray-2 text-ink-gray-7"
			>
				<LucideBell class="size-5" />
			</span>
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="text-base text-ink-gray-9">Notifications</span>
				<span class="truncate text-sm text-ink-gray-6">{{
					notes.device === "on" ? "On for this phone" : "Choose what you hear about"
				}}</span>
			</span>
			<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" />
		</router-link>
	</PageBody>
</template>

<script setup>
import { Avatar, Button } from "frappe-ui";
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import ClaimRow from "@/components/ClaimRow.vue";
import ClaimSheet from "@/components/ClaimSheet.vue";
import PageBody from "@/components/PageBody.vue";
import SectionCard from "@/components/SectionCard.vue";
import StatTiles from "@/components/StatTiles.vue";
import { boot } from "@/boot";
import { notes } from "@/notifications";
import { errorText, get } from "@/utils/api";
import { rupees } from "@/utils/format";

const router = useRouter();

const data = ref(null);
const loading = ref(false);
const error = ref("");

const tiles = computed(() => [
	{ label: "Visits today", value: data.value.today.visits },
	{ label: "Quotes today", value: data.value.today.quotes },
	{ label: "Tasks done", value: data.value.today.tasks_done },
]);

const inr = rupees;
// one claim opened in a sheet with its bills
const viewing = ref(false);
const picked = ref("");

function openClaim(name) {
	picked.value = name;
	viewing.value = true;
}

async function load() {
	loading.value = true;
	error.value = "";
	try {
		data.value = await get("sales_one.api.me.get_me");
	} catch (e) {
		error.value = errorText(e, "Your details couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
}
load();
</script>
