<template>
	<PageBody>
		<header class="flex items-center gap-3">
			<Avatar :label="boot.full_name" :image="boot.user_image" size="3xl" />
			<div class="flex min-w-0 flex-1 flex-col">
				<h1
					class="truncate text-title font-semibold leading-tight tracking-tight text-ink-gray-9"
				>
					{{ boot.full_name }}
				</h1>
				<p class="truncate text-base text-ink-gray-6">
					{{ data?.designation || (boot.is_manager ? "Sales manager" : "Sales") }}
				</p>
			</div>
		</header>

		<DutyStrip :now="now" />

		<div v-if="loading && !data" class="grid grid-cols-3 gap-2.5" aria-busy="true">
			<div
				v-for="n in 3"
				:key="n"
				class="h-20 animate-pulse rounded-card bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<template v-else-if="data">
			<div class="grid grid-cols-3 gap-2.5">
				<div
					v-for="tile in tiles"
					:key="tile.label"
					class="rounded-card border border-outline-gray-1 bg-surface-base px-3 py-3"
				>
					<p
						class="text-2xl font-semibold leading-tight tabular-nums tracking-tight text-ink-gray-9"
					>
						{{ tile.value }}
					</p>
					<p class="text-sm text-ink-gray-6">{{ tile.label }}</p>
				</div>
			</div>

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
					<div
						v-for="row in data.expenses.rows"
						:key="row.name"
						class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3"
					>
						<LucideReceipt class="size-5 shrink-0 text-ink-gray-5" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{
								inr(row.total_claimed_amount)
							}}</span>
							<span class="text-sm text-ink-gray-6">{{
								dayjs(row.posting_date).format("D MMM")
							}}</span>
						</span>
						<span
							class="shrink-0 rounded-full px-2 py-0.5 text-xs font-medium"
							:class="expenseTone(row)"
							>{{ expenseLabel(row) }}</span
						>
					</div>
				</SectionCard>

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

		<!-- on a tablet or laptop the sidebar has these -->
		<nav class="panel flex flex-col md:hidden" aria-label="More">
			<router-link
				v-for="link in links"
				:key="link.label"
				:to="link.to"
				class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
			>
				<span
					class="grid size-9 place-items-center rounded-field bg-surface-gray-2 text-ink-gray-7"
				>
					<LucideBuilding2 v-if="link.icon === 'building'" class="size-5" />
					<LucidePackage v-else-if="link.icon === 'package'" class="size-5" />
					<LucideFileText v-else-if="link.icon === 'file'" class="size-5" />
					<LucideMapPin v-else-if="link.icon === 'map-pin'" class="size-5" />
					<LucideUsers v-else class="size-5" />
				</span>
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="text-base text-ink-gray-9">{{ link.label }}</span>
					<span class="truncate text-sm text-ink-gray-6">{{ link.hint }}</span>
				</span>
				<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" />
			</router-link>
		</nav>
	</PageBody>
</template>

<script setup>
import { Avatar, Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, ref } from "vue";
import { useRouter } from "vue-router";
import DutyStrip from "@/components/DutyStrip.vue";
import PageBody from "@/components/PageBody.vue";
import SectionCard from "@/components/SectionCard.vue";
import { boot } from "@/boot";
import { notes } from "@/notifications";
import { errorText, get } from "@/utils/api";
import { rupees } from "@/utils/format";

const router = useRouter();
const now = ref(dayjs());
const timer = setInterval(() => (now.value = dayjs()), 30000);
onBeforeUnmount(() => clearInterval(timer));

const data = ref(null);
const loading = ref(false);
const error = ref("");

const tiles = computed(() => [
	{ label: "Visits today", value: data.value.today.visits },
	{ label: "Quotes today", value: data.value.today.quotes },
	{ label: "Tasks done", value: data.value.today.tasks_done },
]);

const links = computed(() =>
	[
		{
			label: "Customers",
			hint: "Sales, dues, orders",
			icon: "building",
			to: { name: "Customers" },
		},
		{
			label: "Catalogue and stock",
			hint: "Every item, every warehouse",
			icon: "package",
			to: { name: "Stock" },
		},
		{
			label: "Quotes and orders",
			hint: "What you sent and booked",
			icon: "file",
			to: { name: "Quotes" },
		},
		{ label: "Visits", hint: "Customer visits", icon: "map-pin", to: { name: "Visits" } },
		boot.is_manager && {
			label: "Team",
			hint: "Your people today",
			icon: "users",
			to: { name: "Team" },
		},
	].filter(Boolean)
);

const inr = rupees;
const expenseLabel = (row) =>
	row.docstatus === 0
		? "Draft"
		: row.approval_status === "Rejected"
		? "Rejected"
		: row.status === "Paid"
		? "Paid"
		: row.approval_status === "Approved"
		? "Approved"
		: "Waiting";
const expenseTone = (row) =>
	({
		Paid: "bg-surface-green-2 text-ink-green-8",
		Approved: "bg-surface-green-2 text-ink-green-8",
		Rejected: "bg-surface-red-2 text-ink-red-8",
		Waiting: "bg-surface-amber-2 text-ink-amber-8",
	}[expenseLabel(row)] || "bg-surface-gray-2 text-ink-gray-7");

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
