<template>
	<HomePanel
		:title="alone ? 'Your month' : 'Top sellers this month'"
		:link="{ label: 'Team', open: () => router.push({ name: 'Team' }) }"
	>
		<dl v-if="alone && me" class="grid grid-cols-2 gap-x-4 gap-y-3 px-4 pb-4">
			<div v-for="figure in figures" :key="figure.label" class="flex flex-col">
				<dt class="text-sm text-ink-gray-6">{{ figure.label }}</dt>
				<dd class="text-lg font-semibold tabular-nums text-ink-gray-9">
					{{ figure.value }}
				</dd>
			</div>
		</dl>
		<ul v-else-if="!alone && sellers.length" class="flex flex-col px-2 pb-2">
			<li v-for="row in sellers" :key="row.user">
				<router-link
					:to="dealsOf(row)"
					class="flex items-center gap-3 rounded-field px-2 py-2 transition-colors hover:bg-surface-gray-1"
				>
					<Avatar :label="row.full_name" :image="row.user_image" size="lg" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-sm font-medium text-ink-gray-9">{{
							row.full_name
						}}</span>
						<span class="truncate text-xs tabular-nums text-ink-gray-6">
							{{ row.won_count }} won<template v-if="row.win_rate !== null">
								· {{ row.win_rate }}% win rate</template
							>
						</span>
					</span>
					<span class="shrink-0 text-sm font-semibold tabular-nums text-ink-gray-9">{{
						row.won_value ? money(row.won_value) : "–"
					}}</span>
				</router-link>
			</li>
		</ul>
		<p v-else class="px-4 pb-4 text-base text-ink-gray-6">No deals won yet this month.</p>
	</HomePanel>
</template>

<script setup>
// Home's month: a salesperson's own results, or a manager's best sellers by value won.
import { Avatar } from "frappe-ui";
import { computed } from "vue";
import { useRouter } from "vue-router";
import HomePanel from "@/components/HomePanel.vue";
import { money } from "@/utils/format";

const TOP = 5;
const props = defineProps({ month: { type: Object, required: true } });
const router = useRouter();

const alone = computed(() => props.month.reach === "me");
const me = computed(() => props.month.rows[0]);
// the server sends them by value won
const sellers = computed(() => props.month.rows.filter((row) => row.won_count).slice(0, TOP));
const figures = computed(() => [
	{ label: "Win rate", value: me.value.win_rate === null ? "–" : `${me.value.win_rate}%` },
	{ label: "Deals lost", value: me.value.lost_count },
	{ label: "Quotes made", value: me.value.quotes },
	{ label: "Tasks done", value: me.value.tasks_done },
]);

const dealsOf = (row) =>
	row.is_me
		? { name: "Pipeline" }
		: { name: "Pipeline", query: { reach: "team", owner: row.user, name: row.full_name } };
</script>
