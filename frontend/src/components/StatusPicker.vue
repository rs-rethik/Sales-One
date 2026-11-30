<template>
	<Popover v-if="onDuty" side="bottom" align="end">
		<template #trigger>
			<button
				type="button"
				class="tap flex items-center gap-2 rounded-full border border-outline-gray-2 bg-surface-base py-1 pl-2.5 pr-2 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-1 active:bg-surface-gray-2"
				:aria-label="`Your status: ${current.label}. Change status`"
			>
				<span class="size-2.5 shrink-0 rounded-full" :class="current.dot" />
				{{ current.label }}
				<LucideChevronDown class="size-3.5 text-ink-gray-5" />
			</button>
		</template>
		<template #default="{ close }">
			<div role="menu" aria-label="Change your status" class="flex w-64 flex-col p-1.5">
				<p class="px-2.5 pb-1.5 pt-1 text-xs font-medium text-ink-gray-5">
					Set your status
				</p>
				<button
					v-for="option in STATUSES"
					:key="option.value"
					type="button"
					role="menuitemradio"
					:aria-checked="option.value === attendance.work_mode"
					class="flex items-center gap-3 rounded-control px-2.5 py-2 text-left hover:bg-surface-gray-2 active:bg-surface-gray-3 disabled:opacity-60"
					:disabled="busy"
					@click="pick(option, close)"
				>
					<span class="size-2.5 shrink-0 rounded-full" :class="option.dot" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-base text-ink-gray-9">{{ option.label }}</span>
						<span class="text-sm text-ink-gray-6">{{ option.hint }}</span>
					</span>
					<LucideCheck
						v-if="option.value === attendance.work_mode"
						class="size-4 shrink-0 text-ink-gray-8"
					/>
				</button>
				<p class="px-2.5 pb-1 pt-1.5 text-xs text-ink-gray-5">
					Since {{ timeOf(attendance.status_since) }}
				</p>
			</div>
		</template>
	</Popover>
	<span
		v-else-if="attendance.state === 'ended'"
		class="flex items-center gap-2 rounded-full bg-surface-gray-2 py-1 pl-2.5 pr-3 text-sm font-medium text-ink-gray-7"
	>
		<span class="size-2.5 rounded-full" :class="OFF_DUTY.dot" />
		{{ OFF_DUTY.label }}
	</span>
</template>

<script setup>
import { Popover } from "frappe-ui";
import { toast } from "@/utils/toast";
import { computed, ref } from "vue";
import { attendance, setStatus } from "@/attendance";
import { errorText } from "@/utils/api";
import { timeOf } from "@/utils/format";
import { OFF_DUTY, STATUSES, statusOf } from "@/utils/status";

const busy = ref(false);
const onDuty = computed(() => attendance.state === "on_duty");
const current = computed(() => statusOf(attendance.work_mode));

async function pick(option, close) {
	if (option.value === attendance.work_mode) return close();
	busy.value = true;
	try {
		await setStatus(option.value);
		close();
		toast.success(`Status: ${option.label}`);
	} catch (e) {
		toast.error(errorText(e, "Your status couldn't be changed. Try again."));
	} finally {
		busy.value = false;
	}
}
</script>
