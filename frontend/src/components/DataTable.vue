<template>
	<section
		ref="box"
		class="panel table-box"
		:class="tooWide ? 'overflow-x-auto overflow-y-hidden' : 'overflow-clip'"
	>
		<table ref="table" class="w-full text-left text-sm">
			<thead class="pinned-head">
				<tr>
					<th
						v-for="column in columns"
						:key="column.field"
						:class="[
							column.share && `share-${column.share}`,
							column.right && 'text-right',
						]"
						:aria-sort="
							column.sort === false
								? undefined
								: sort !== column.field
								? 'none'
								: descending
								? 'descending'
								: 'ascending'
						"
					>
						<span
							v-if="column.sort === false"
							:class="column.right && 'justify-end'"
							>{{ column.label }}</span
						>
						<button
							v-else
							type="button"
							class="gap-1 hover:bg-surface-gray-2 hover:text-ink-gray-9"
							:class="[
								sort === column.field && 'text-ink-gray-9',
								column.right && 'justify-end',
							]"
							@click="emit('sort', column.field)"
						>
							{{ column.label }}
							<component
								:is="descending ? LucideArrowDown : LucideArrowUp"
								v-if="sort === column.field"
								class="size-3.5 shrink-0"
								aria-hidden="true"
							/>
						</button>
					</th>
				</tr>
			</thead>
			<tbody>
				<template v-for="(row, index) in rows" :key="row.name">
					<!-- the first row of a group: "Overdue", "Today" -->
					<tr
						v-if="headings[index]"
						class="group-row border-t border-outline-gray-1 bg-surface-gray-1"
					>
						<th :colspan="columns.length" scope="colgroup">
							<span
								class="gap-2 text-sm font-semibold"
								:class="
									headings[index].alert ? 'text-ink-red-7' : 'text-ink-gray-8'
								"
							>
								{{ headings[index].label }}
							</span>
						</th>
					</tr>
					<tr
						class="border-t border-outline-gray-1"
						:class="opens(row) && 'cursor-pointer hover:bg-surface-gray-1'"
						@click="opens(row) && emit('open', row)"
					>
						<td
							v-for="column in columns"
							:key="column.field"
							:class="[
								column.share && `share-${column.share}`,
								column.right && 'text-right',
							]"
						>
							<slot v-if="column.kind === 'slot'" :name="column.field" :row="row" />
							<div
								v-else-if="column.kind === 'main'"
								class="flex items-center gap-3"
							>
								<InitialsAvatar
									v-if="column.second && column.avatar !== false"
									:name="column.text(row)"
									square
									class="row-avatar"
								/>
								<div class="min-w-0 flex-1">
									<component
										:is="opens(row) ? 'button' : 'span'"
										:type="opens(row) ? 'button' : undefined"
										class="block max-w-full truncate rounded-control text-left text-base font-semibold text-ink-gray-9"
										:title="column.text(row)"
										@click.stop="opens(row) && emit('open', row)"
									>
										{{ column.text(row) }}
									</component>
									<span
										v-if="column.second?.(row)"
										class="block truncate text-ink-gray-6"
										:title="column.second(row)"
										>{{ column.second(row) }}</span
									>
								</div>
							</div>
							<StatusBadge
								v-else-if="column.kind === 'badge' && column.badge(row)"
								:badge="column.badge(row)"
								:dot="column.dot"
								class="badge inline-block truncate align-middle"
								:title="column.badge(row).text"
							/>
							<div
								v-else-if="column.kind === 'person' && column.text(row)"
								class="flex items-center gap-2"
								:title="column.text(row)"
							>
								<InitialsAvatar :name="column.text(row)" size="xs" />
								<span class="min-w-0 truncate text-ink-gray-8">{{
									column.text(row)
								}}</span>
							</div>
							<span
								v-else
								class="block tabular-nums"
								:class="[
									!column.text?.(row)
										? 'text-ink-gray-5'
										: column.strong
										? 'font-semibold text-ink-gray-9'
										: 'text-ink-gray-7',
									column.share && 'truncate',
								]"
								:title="column.hover?.(row) || column.text?.(row) || undefined"
								>{{ column.text?.(row) || "–" }}</span
							>
						</td>
					</tr>
				</template>
			</tbody>
			<tfoot
				v-if="totals && rows.length"
				class="border-t border-outline-gray-3 bg-surface-gray-1 font-semibold text-ink-gray-9"
			>
				<tr>
					<td
						v-for="(column, index) in columns"
						:key="column.field"
						class="tabular-nums"
						:class="column.right && 'text-right'"
					>
						{{ totals[column.field] || (index ? "" : "Total") }}
					</td>
				</tr>
			</tfoot>
		</table>
		<p
			v-if="!rows.length"
			class="border-t border-outline-gray-1 px-4 py-10 text-center text-base text-ink-gray-6"
		>
			<slot name="empty" />
		</p>
		<footer
			v-else
			class="flex min-h-12 flex-wrap items-center gap-x-3 gap-y-1 border-t border-outline-gray-1 bg-surface-gray-1 px-4 py-2 text-sm text-ink-gray-6"
		>
			<span class="tabular-nums">Showing {{ shown }} {{ noun }}</span>
			<button
				v-if="rows.length < count"
				type="button"
				class="tap rounded-control px-1 py-1 font-semibold text-brand-ink hover:underline disabled:opacity-60"
				:disabled="busy"
				@click="emit('more')"
			>
				{{ busy ? "Loading…" : "Show more" }}
			</button>
			<span v-if="total" class="ml-auto flex items-baseline gap-2.5">
				{{ total.label }}
				<strong class="text-base font-bold tabular-nums text-ink-gray-9">{{
					total.text
				}}</strong>
			</span>
		</footer>
	</section>
</template>

<script setup>
// The app's table, on a tablet or laptop: a row for each record, its headings pinned, sorted by a tap on
// a column's name. The columns are as wide as what they hold; the lesser ones go when it is tight.
//
// A column: { field, label, kind, text(row), right, strong, sort, share, drop }.
//   kind   "main" (a name that opens the row; with second(row), initials, unless `avatar` is false, and
//          a second line), "badge"
//          (badge(row), with a dot if `dot`), "person" (initials and name), "slot" (the page's own, in
//          the slot named after its field), or plain text
//   share  "main" or "name": it takes the free width, and is cut short when there is little
//   drop   the order columns leave in when they don't all fit: 1 goes first
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import LucideArrowDown from "~icons/lucide/arrow-down";
import LucideArrowUp from "~icons/lucide/arrow-up";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import StatusBadge from "@/components/StatusBadge.vue";

const props = defineProps({
	columns: { type: Array, required: true },
	rows: { type: Array, required: true },
	// how many the whole list has, and what they are: "deals"
	count: { type: Number, required: true },
	noun: { type: String, required: true },
	// more are there, but not how many
	openEnded: { type: Boolean, default: false },
	// the whole list's sum: { label, text }
	total: { type: Object, default: null },
	// each column's own sum over the whole list, as text by its field, in a last row
	totals: { type: Object, default: null },
	sort: { type: String, default: "" },
	descending: { type: Boolean, default: true },
	busy: { type: Boolean, default: false },
	// the group a row is in, { label, alert }, for rows that come in groups; a heading starts each
	group: { type: Function, default: null },
	// which rows open something
	opens: { type: Function, default: () => true },
});
const emit = defineEmits(["open", "sort", "more"]);

const number = (value) => value.toLocaleString("en-IN");
const shown = computed(() =>
	props.rows.length < props.count && !props.openEnded
		? `${number(props.rows.length)} of ${number(props.count)}`
		: number(props.rows.length)
);

const headings = computed(() =>
	!props.group
		? []
		: props.rows.map((row, index) => {
				const heading = props.group(row);
				const before = index && props.group(props.rows[index - 1]);
				return before?.label === heading.label ? null : heading;
		  })
);

const dropped = ref(0);
// not even the last few fit: only then does the box scroll sideways, which unpins the headings
const tooWide = ref(false);
const columns = computed(() => props.columns.filter((c) => !c.drop || c.drop > dropped.value));
const lastDrop = computed(() => Math.max(0, ...props.columns.map((c) => c.drop || 0)));

// every column that fits: all of them, then one fewer until the table is no wider than its box
const box = ref(null);
const table = ref(null);
let latest = 0;
async function fit() {
	const ticket = ++latest;
	dropped.value = 0;
	await nextTick();
	const over = () => box.value && table.value.offsetWidth > box.value.clientWidth;
	while (ticket === latest && over() && dropped.value < lastDrop.value) {
		dropped.value++;
		await nextTick();
	}
	if (ticket === latest) tooWide.value = Boolean(over());
}
let width = 0;
const observer = new ResizeObserver(([entry]) => {
	if (entry.contentRect.width === width) return;
	width = entry.contentRect.width;
	fit();
});
onMounted(() => observer.observe(box.value));
onBeforeUnmount(() => observer.disconnect());
watch([() => props.columns, () => props.rows.length, () => props.rows, () => props.sort], fit);
</script>

<style scoped>
.table-box {
	container-type: inline-size;
}
table {
	--main: 15rem;
	--name: 8.5rem;
	--badge: 13rem;
	--cell: 0.625rem;
}
@container (min-width: 72rem) {
	table {
		--main: 18rem;
		--name: 9.5rem;
		--cell: 1rem;
	}
}
th,
td {
	width: 1px;
	white-space: nowrap;
}
td {
	height: 3.5rem;
	padding: 0.5rem var(--cell);
	vertical-align: middle;
}
/* the whole heading sorts, not only its word: an easy target for a finger */
th {
	padding: 0;
}
th > * {
	@apply flex w-full items-center;
	min-height: 2.375rem;
	padding-inline: var(--cell);
	/* a button doesn't take these from the heading by itself */
	font-weight: inherit;
	letter-spacing: inherit;
	text-transform: inherit;
}
@media (pointer: coarse) {
	th > * {
		min-height: 2.75rem;
	}
}
.group-row th > * {
	min-height: 2.25rem;
	padding-top: 0.25rem;
}
td:first-child,
th:first-child > * {
	padding-left: 1rem;
}
td:last-child,
th:last-child > * {
	padding-right: 1rem;
}
/* the free width goes to the names, most of it to the main one */
.share-main {
	width: auto;
}
.share-name {
	width: 12%;
}
th.share-main > * {
	min-width: var(--main);
}
th.share-name > * {
	min-width: var(--name);
}
/* a long name never widens its column: it fills what the column has */
td.share-main > *,
td.share-name > * {
	width: 0;
	min-width: 100%;
}
.badge {
	max-width: var(--badge);
}
@container (max-width: 48rem) {
	table {
		--main: 9.5rem;
		--name: 6.5rem;
		--badge: 7.5rem;
		--cell: 0.5rem;
	}
	.row-avatar {
		display: none;
	}
}
</style>
