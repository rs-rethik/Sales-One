<template>
	<Dialog v-model="open" :options="{ size: 'lg' }">
		<template #body>
			<div class="flex flex-col gap-4 p-5">
				<div v-if="loading" class="flex flex-col gap-3" aria-busy="true">
					<div class="h-6 w-2/3 animate-pulse rounded bg-surface-gray-2" />
					<div class="h-4 w-1/3 animate-pulse rounded bg-surface-gray-2" />
					<div class="h-20 animate-pulse rounded-field bg-surface-gray-2" />
				</div>
				<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
				<template v-else-if="record">
					<header class="flex items-start gap-3">
						<InitialsAvatar :name="record.title" />
						<div class="flex min-w-0 flex-1 flex-col gap-0.5">
							<h2 class="text-lg font-semibold leading-snug text-ink-gray-9">
								{{ record.title }}
							</h2>
							<p class="text-sm text-ink-gray-6">
								{{ record.doctype === "CRM Deal" ? "Deal" : "Lead" }} ·
								{{ record.status }}
								<template v-if="record.deal_value">
									·
									{{
										money(record.deal_value, record.currency || currency)
									}}</template
								>
							</p>
						</div>
						<Button
							variant="ghost"
							class="tap shrink-0"
							aria-label="Close"
							@click="open = false"
						>
							<template #icon><LucideX class="size-4" /></template>
						</Button>
					</header>

					<dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-base">
						<template v-for="item in details" :key="item.label">
							<dt class="text-ink-gray-6">{{ item.label }}</dt>
							<dd class="min-w-0 truncate text-ink-gray-9">{{ item.value }}</dd>
						</template>
					</dl>

					<div v-if="record.mobile_no || record.email" class="flex flex-wrap gap-2">
						<a
							v-if="record.mobile_no"
							:href="`tel:${record.mobile_no}`"
							class="contact-btn"
						>
							<LucidePhone class="size-4" /> Call {{ record.mobile_no }}
						</a>
						<a
							v-if="record.email"
							:href="`mailto:${record.email}`"
							class="contact-btn"
						>
							<LucideMail class="size-4" /> Email
						</a>
					</div>

					<section class="flex flex-col gap-2">
						<h3 class="text-sm font-semibold text-ink-gray-8">Open follow-ups</h3>
						<ul v-if="record.tasks.length" class="flex flex-col gap-1.5">
							<li
								v-for="task in record.tasks"
								:key="task.name"
								class="flex items-center gap-2 rounded-field bg-surface-gray-1 px-3 py-2 text-base"
							>
								<span class="min-w-0 flex-1 truncate text-ink-gray-9">{{
									task.title
								}}</span>
								<span
									v-if="task.due_date"
									class="shrink-0 text-sm text-ink-gray-6"
									>{{ dueText(task.due_date) }}</span
								>
							</li>
						</ul>
						<p v-else class="text-base text-ink-gray-6">No open follow-ups.</p>
					</section>
					<p class="text-sm text-ink-gray-5">
						The full deal and lead screens arrive with Sales One's Pipeline.
					</p>
				</template>
			</div>
		</template>
	</Dialog>
</template>

<script setup>
import { Button, Dialog } from "frappe-ui";
import { computed, ref, watch } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import { errorText, get } from "@/utils/api";
import { dueText, money } from "@/utils/format";

// v-model holds { doctype, name } of the record to show, or null.
const target = defineModel({ type: Object, default: null });
defineProps({ currency: { type: String, default: "INR" } });

const record = ref(null);
const loading = ref(false);
const error = ref("");

const open = computed({
	get: () => !!target.value,
	set: (value) => !value && (target.value = null),
});

const details = computed(() => {
	const r = record.value;
	return [
		{ label: "Organization", value: r.organization },
		{ label: "Contact", value: r.lead_name },
		{ label: "Source", value: r.source },
		{ label: "Closing", value: r.expected_closure_date },
	].filter((item) => item.value && item.value !== r.title);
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

<style scoped>
.contact-btn {
	display: inline-flex;
	align-items: center;
	gap: 0.375rem;
	border-radius: var(--radius-field);
	background: var(--surface-gray-2);
	padding: 0.5rem 0.875rem;
	font-size: 0.9375rem;
	font-weight: 500;
	color: var(--ink-gray-9);
}
.contact-btn:hover {
	background: var(--surface-gray-3);
}
</style>
