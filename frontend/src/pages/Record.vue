<template>
	<PageBody back="Pipeline" :back-to="{ name: 'Pipeline' }">
		<div v-if="loading && !record" class="flex flex-col gap-3" aria-busy="true">
			<div class="h-16 animate-pulse rounded-2xl bg-surface-gray-2" />
			<div class="h-12 animate-pulse rounded-2xl bg-surface-gray-2" />
			<div class="h-28 animate-pulse rounded-2xl bg-surface-gray-2" />
			<div class="h-48 animate-pulse rounded-2xl bg-surface-gray-2" />
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>

		<template v-else-if="record">
			<header class="flex items-start gap-3">
				<InitialsAvatar :name="record.title" />
				<div class="flex min-w-0 flex-1 flex-col gap-0.5">
					<h1
						class="text-[22px] font-semibold leading-tight tracking-tight text-ink-gray-9"
					>
						{{ record.title }}
					</h1>
					<p class="truncate text-base text-ink-gray-6">{{ headline }}</p>
				</div>
				<span
					class="mt-1 shrink-0 rounded-full px-2.5 py-1 text-sm font-medium"
					:class="stageTone"
				>
					{{ record.status }}
				</span>
			</header>

			<!-- one row of actions: the teal one is the next thing to do -->
			<div class="grid grid-cols-4 gap-2">
				<a
					v-if="record.mobile_no"
					:href="`tel:${record.mobile_no}`"
					class="action"
					:class="primary === 'call' && 'action-primary'"
				>
					<LucidePhone class="size-5" /> Call
				</a>
				<span v-else class="action action-off" title="No phone number"
					><LucidePhone class="size-5" /> Call</span
				>
				<a
					v-if="record.chat && boot.has_inbox"
					:href="`/whatsapp/inbox/${encodeURIComponent(record.chat)}`"
					class="action"
					@click.prevent="
						openConnect(`/inbox/${encodeURIComponent(record.chat)}`, $event)
					"
				>
					<LucideMessageCircle class="size-5" /> Chat
				</a>
				<span v-else class="action action-off" title="No WhatsApp chat linked"
					><LucideMessageCircle class="size-5" /> Chat</span
				>
				<router-link :to="{ name: 'VisitCheckIn', query: context }" class="action">
					<LucideMapPin class="size-5" /> Visit
				</router-link>
				<router-link
					:to="{ name: 'NewQuotation', query: context }"
					class="action"
					:class="primary === 'quote' && 'action-primary'"
				>
					<LucideFileText class="size-5" />
					{{ record.status === "Won" ? "Order" : "Quote" }}
				</router-link>
			</div>

			<!-- next step, like Pranera Connect's CRM panel -->
			<section class="panel flex flex-col gap-3 p-4">
				<div class="flex items-center gap-2">
					<h2 class="flex-1 text-sm font-semibold text-ink-gray-8">
						Next step<template v-if="record.next_task?.due_date">
							· {{ dueText(record.next_task.due_date).toLowerCase() }}</template
						>
					</h2>
					<button
						type="button"
						class="flex items-center gap-1 rounded-lg px-2 py-1 text-sm text-ink-gray-6 hover:bg-surface-gray-2"
						@click="
							openNew({
								doctype: record.doctype,
								name: record.name,
								title: record.title,
							})
						"
					>
						<LucidePlus class="size-4" /> Add
					</button>
				</div>
				<template v-if="record.next_task">
					<p class="text-base text-ink-gray-9">{{ record.next_task.title }}</p>
					<div class="flex justify-end gap-2">
						<MoveTaskMenu
							:title="record.next_task.title"
							:busy="busy === 'move'"
							@move="(day) => changeTask('move_task', { due_date: day }, 'move')"
						/>
						<Button
							variant="solid"
							:loading="busy === 'done'"
							@click="changeTask('complete_task', {}, 'done')"
						>
							<template #prefix><LucideCheck class="size-4" /></template>
							Done
						</Button>
					</div>
				</template>
				<p v-else class="text-base text-ink-gray-6">
					No follow-up planned. Add one so this {{ kind.toLowerCase() }} doesn't go
					quiet.
				</p>
				<p
					v-if="record.next_step && record.next_step !== record.next_task?.title"
					class="text-sm text-ink-gray-6"
				>
					Noted in CRM: {{ record.next_step }}
				</p>
			</section>

			<!-- where it is in the pipeline -->
			<ol class="-mx-4 flex gap-1.5 overflow-x-auto px-4" :aria-label="`${kind} stages`">
				<li
					v-for="stage in openStages"
					:key="stage.name"
					class="shrink-0 rounded-full px-3 py-1 text-sm"
					:class="
						stage.name === record.status
							? 'bg-surface-gray-10 font-medium text-ink-base'
							: passed(stage)
							? 'bg-surface-green-2 text-ink-green-8'
							: 'bg-surface-gray-2 text-ink-gray-6'
					"
				>
					{{ stage.name }}
				</li>
			</ol>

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

			<section v-else-if="tab === 'quotes'" class="panel flex flex-col">
				<p v-if="!record.quotes.length" class="px-4 py-4 text-base text-ink-gray-6">
					No quotations for {{ record.organization || "this customer" }} yet.
				</p>
				<div
					v-for="quote in record.quotes"
					:key="quote.name"
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
				>
					<LucideFileText class="size-5 shrink-0 text-ink-gray-5" />
					<div class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base text-ink-gray-9">{{ quote.name }}</span>
						<span class="truncate text-sm text-ink-gray-6">
							{{ docState(quote)
							}}<template v-if="quote.valid_till">
								· valid till
								{{ dayjs(quote.valid_till).format("D MMM") }}</template
							>
						</span>
					</div>
					<span class="shrink-0 text-base font-medium tabular-nums text-ink-gray-9">{{
						money(quote.grand_total, quote.currency)
					}}</span>
				</div>
			</section>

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
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0 hover:bg-surface-gray-1"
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
import { Button, toast } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref } from "vue";
import { useRoute } from "vue-router";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import MoveTaskMenu from "@/components/MoveTaskMenu.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import TimeLine from "@/components/TimeLine.vue";
import { boot } from "@/boot";
import { errorText, get, post } from "@/utils/api";
import { docState } from "@/utils/documents";
import { dueText, money } from "@/utils/format";
import { openNew } from "@/ui";
import { openConnect } from "@/utils/connect";

const props = defineProps({ name: { type: String, required: true } });
const route = useRoute();
const doctype = route.meta.doctype;
const kind = doctype === "CRM Deal" ? "Deal" : "Lead";

const record = ref(null);
const loading = ref(false);
const error = ref("");
const busy = ref("");
const tab = ref("activity");

const context = computed(() => ({ doctype, name: props.name, title: record.value?.title }));
const primary = computed(() => (doctype === "CRM Deal" ? "quote" : "call"));
const openStages = computed(() =>
	(record.value?.stages || []).filter(
		(s) => !["Won", "Lost"].includes(s.type) || s.name === record.value.status
	)
);
const stageType = computed(
	() => record.value?.stages.find((s) => s.name === record.value.status)?.type
);
const stageTone = computed(
	() =>
		({
			Won: "bg-surface-green-2 text-ink-green-8",
			Lost: "bg-surface-red-2 text-ink-red-8",
		}[stageType.value] || "bg-surface-blue-2 text-ink-blue-8")
);

const headline = computed(() => {
	const r = record.value;
	return (
		[
			r.deal_value && money(r.deal_value, r.currency),
			r.lead_name !== r.title && r.lead_name,
			doctype === "CRM Lead" && r.organization !== r.title && r.organization,
		]
			.filter(Boolean)
			.join(" · ") || kind
	);
});

const tabs = computed(() => [
	{ value: "activity", label: "Activity" },
	{ value: "details", label: "Details" },
	{ value: "quotes", label: "Quotes", count: record.value?.quotes.length || undefined },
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
		{ label: "Value", value: r.deal_value && money(r.deal_value, r.currency) },
		{ label: "Probability", value: r.probability && `${r.probability}%` },
		{
			label: "Closing",
			value: r.expected_closure_date && dayjs(r.expected_closure_date).format("D MMM YYYY"),
		},
		{ label: "Lost because", value: r.lost_reason },
		{ label: "Created", value: dayjs(r.creation).format("D MMM YYYY") },
	].filter((item) => item.value);
});

function passed(stage) {
	const stages = openStages.value.map((s) => s.name);
	return stages.indexOf(stage.name) < stages.indexOf(record.value.status);
}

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
			`This ${kind.toLowerCase()} couldn't be opened. It may have been removed, or you may not have access.`
		);
	} finally {
		loading.value = false;
	}
}

async function changeTask(method, values, which) {
	busy.value = which;
	try {
		await post(`sales_one.api.today.${method}`, {
			task: record.value.next_task.name,
			...values,
		});
		toast.success(
			which === "done" ? "Done" : `Moved to ${dayjs(values.due_date).format("ddd D MMM")}`
		);
		await load();
	} catch (e) {
		toast.error(errorText(e, "The follow-up couldn't be changed. Try again."));
	} finally {
		busy.value = "";
	}
}

load();
</script>

<style scoped>
.action {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 0.25rem;
	border-radius: 0.875rem;
	border: 1px solid var(--outline-gray-1);
	background: var(--surface-base);
	padding: 0.625rem 0.25rem;
	font-size: 0.875rem;
	font-weight: 500;
	color: var(--ink-gray-8);
}
.action:hover {
	background: var(--surface-gray-1);
}
.action-primary {
	border-color: transparent;
	background: var(--surface-gray-10);
	color: var(--ink-base);
}
.action-primary:hover {
	background: var(--surface-gray-10);
	opacity: 0.92;
}
.action-off {
	color: var(--ink-gray-4);
	cursor: not-allowed;
}
.action-off:hover {
	background: var(--surface-base);
}
</style>
