<template>
	<BottomSheet v-model="open" :title="sheetTitle" :subtitle="sheetSubtitle">
		<div class="flex flex-col gap-5 px-5 pb-5 pt-1">
			<div v-if="loading" class="flex flex-col gap-3" aria-busy="true">
				<div class="h-9 w-1/2 animate-pulse rounded-control bg-surface-gray-2" />
				<div class="h-28 animate-pulse rounded-field bg-surface-gray-2" />
			</div>
			<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>

			<template v-else-if="record">
				<!-- a deal leads with its value; a lead has none -->
				<p
					v-if="isDeal"
					class="truncate font-bold leading-tight tracking-tight tabular-nums"
					:class="
						record.deal_value
							? 'text-[2rem] text-ink-gray-9'
							: 'text-lg text-ink-gray-5'
					"
				>
					{{ valueText }}
				</p>

				<!-- where it stands: a big target to change it, as on the full record -->
				<button
					v-if="record.can_edit"
					type="button"
					class="tap flex min-h-12 w-full items-center gap-3 rounded-field px-4 py-2.5 text-left"
					:class="stageTone"
					:aria-label="`Status: ${record.status}. Change status`"
					@click="moving = true"
				>
					<span class="size-2.5 shrink-0 rounded-full" :class="stageDot" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-xs font-medium opacity-75">Status</span>
						<span class="truncate text-base font-semibold">{{ record.status }}</span>
					</span>
					<span class="flex shrink-0 items-center gap-1 text-sm font-medium">
						Change <LucideChevronDown class="size-4" />
					</span>
				</button>
				<p
					v-else
					class="flex min-h-12 items-center gap-3 rounded-field px-4 py-2.5"
					:class="stageTone"
				>
					<span class="size-2.5 shrink-0 rounded-full" :class="stageDot" />
					<span class="text-base font-semibold">{{ record.status }}</span>
				</p>

				<!-- the customer's contact person: who to call or message -->
				<section
					class="flex flex-col gap-3 rounded-card border border-outline-gray-2 p-3.5"
					aria-label="Contact"
				>
					<div class="flex items-center gap-3">
						<InitialsAvatar :name="contactName" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base font-semibold text-ink-gray-9">{{
								contactName
							}}</span>
							<a
								v-if="record.mobile_no"
								:href="`tel:${record.mobile_no}`"
								class="truncate text-sm tabular-nums text-ink-gray-7"
								>{{ record.mobile_no }}</a
							>
							<span v-else class="text-sm text-ink-gray-5">No mobile number</span>
						</span>
					</div>
					<div v-if="record.mobile_no" class="grid grid-cols-2 gap-2">
						<a
							:href="`tel:${record.mobile_no}`"
							class="tap flex h-11 items-center justify-center gap-2 rounded-pill bg-surface-gray-2 text-base font-medium text-ink-gray-9 hover:bg-surface-gray-3"
							:aria-label="`Call ${contactName}`"
						>
							<LucidePhone class="size-4" /> Call
						</a>
						<button
							v-if="canMessage"
							type="button"
							class="tap flex h-11 items-center justify-center gap-2 rounded-pill bg-[#25D366]/15 text-base font-medium text-[#0b7a3a] hover:bg-[#25D366]/25"
							:aria-label="`WhatsApp ${contactName}`"
							@click="message"
						>
							<LucideMessageCircle class="size-4" /> WhatsApp
						</button>
					</div>
				</section>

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
					<h3 class="pb-1 text-sm font-semibold text-ink-gray-6">Our team</h3>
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
					<p v-if="!record.people.length" class="text-base text-ink-gray-6">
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
				<button
					v-if="record.email && boot.has_mail"
					type="button"
					class="flex h-11 items-center gap-2 rounded-pill bg-surface-gray-2 px-4 text-base font-medium text-ink-gray-9 hover:bg-surface-gray-3"
					@click="email"
				>
					<LucideMail class="size-4" /> Email
				</button>
				<a
					v-else-if="record.email"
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
		<StageSheet
			v-if="record?.can_edit"
			v-model="moving"
			:doctype="record.doctype"
			:name="target?.name || record.name"
			:status="record.status"
			:stages="record.stages"
			:reasons="record.lost_reasons"
			:has-deal="Boolean(record.deal)"
			:can-convert="Boolean(record.is_mine)"
			@moved="moved"
			@convert="convert"
		/>
	</BottomSheet>
</template>

<script setup>
// The quick view of a deal or lead, from a list: its value and status, the key facts, who is on it and
// its open follow-ups, with a way into the full record.
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import BottomSheet from "@/components/BottomSheet.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import StageSheet from "@/components/StageSheet.vue";
import { boot } from "@/boot";
import { openCompose } from "@/ui";
import { errorText, get } from "@/utils/api";
import { convertLead } from "@/utils/convert";
import { toast } from "@/utils/toast";
import { dueText, money } from "@/utils/format";

// v-model holds { doctype, name } of the record to show, or null.
const target = defineModel({ type: Object, default: null });
const props = defineProps({ currency: { type: String, default: "INR" } });
// the status changed: the list behind refreshes
const emit = defineEmits(["moved"]);

const router = useRouter();
const record = ref(null);
const moving = ref(false);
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
const contactName = computed(() => record.value.lead_name || record.value.title);
const context = computed(() => ({
	doctype: record.value.doctype,
	name: record.value.name,
	title: record.value.title,
}));
// WhatsApp: the linked chat, or a new one to the contact's mobile
const canMessage = computed(() => boot.has_inbox);

function message() {
	open.value = false;
	if (record.value.chat)
		router.push({ name: "ChatThread", params: { name: record.value.chat } });
	else openCompose("whatsapp", { phone: record.value.mobile_no, record: context.value });
}

function email() {
	const to = record.value.email;
	open.value = false;
	openCompose("email", { email: to, record: context.value });
}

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

const stageType = computed(
	() => record.value?.stages?.find((s) => s.name === record.value.status)?.type
);
const stageDot = computed(
	() =>
		({ Won: "bg-success", Lost: "bg-danger", "On Hold": "bg-warning" }[stageType.value] ||
		"bg-brand")
);
const stageTone = computed(
	() =>
		({
			Won: "bg-surface-green-2 text-ink-green-8",
			Lost: "bg-surface-red-2 text-ink-red-8",
			"On Hold": "bg-surface-amber-2 text-ink-amber-8",
		}[stageType.value] || "bg-brand-soft text-brand-ink")
);

// a Won status picked for a lead: it becomes a deal, on the wizard or the deal's own page
async function convert(status) {
	const name = target.value?.name || record.value.name;
	open.value = false;
	try {
		await convertLead(router, name, status);
	} catch (e) {
		toast.error(errorText(e, "The lead couldn't be converted. Try again."));
	}
}

// read again in place, so the sheet shows the new status without flashing back to loading
async function moved() {
	emit("moved");
	try {
		record.value = await get("sales_one.api.today.get_record", target.value);
	} catch {
		// the change is saved; the sheet keeps what it had
	}
}

watch(target, load);

async function load(value) {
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
}
</script>
