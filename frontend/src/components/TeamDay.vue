<template>
	<BottomSheet v-model="open" :title="`${firstName(name) || 'Their'}'s day`" subtitle="Today">
		<p v-if="error" role="alert" class="px-5 py-6 text-base text-ink-red-7">{{ error }}</p>
		<p v-else-if="loading" class="px-5 py-6 text-base text-ink-gray-6">Loading…</p>
		<p v-else-if="!events.length" class="px-5 py-6 text-base text-ink-gray-6">
			Hasn't started the day yet.
		</p>
		<!-- the day in order: each check-in, status change and check-out, with where it was made -->
		<ol v-else class="flex flex-col px-5 pb-5" aria-label="Today, in order">
			<li v-for="(event, index) in events" :key="index" class="flex gap-3">
				<span class="flex w-8 shrink-0 flex-col items-center">
					<span
						class="grid size-8 shrink-0 place-items-center rounded-full"
						:class="iconTone(event)"
					>
						<LucideLogIn
							v-if="event.kind === 'in'"
							class="size-4"
							aria-hidden="true"
						/>
						<LucideLogOut
							v-else-if="event.kind === 'out'"
							class="size-4"
							aria-hidden="true"
						/>
						<LucideRepeat v-else class="size-4" aria-hidden="true" />
					</span>
					<span
						v-if="index < events.length - 1"
						class="w-px flex-1 bg-outline-gray-2"
						aria-hidden="true"
					/>
				</span>
				<div class="flex min-w-0 flex-1 flex-col gap-0.5 pb-5">
					<div class="flex items-baseline gap-2">
						<span class="min-w-0 flex-1 text-base font-semibold text-ink-gray-9">{{
							title(event)
						}}</span>
						<span class="shrink-0 text-sm tabular-nums text-ink-gray-6">{{
							timeOf(event.time)
						}}</span>
					</div>
					<a
						v-if="event.place"
						:href="mapUrl(event.place)"
						target="_blank"
						rel="noopener"
						class="flex items-center gap-1 self-start text-sm font-medium text-brand-ink hover:underline"
					>
						<LucideMapPin class="size-3.5 shrink-0" aria-hidden="true" />
						See on map
						<span v-if="accuracyText(event.place)" class="font-normal text-ink-gray-5"
							>· {{ accuracyText(event.place) }}</span
						>
					</a>
					<span v-else-if="event.kind !== 'status'" class="text-sm text-ink-gray-5"
						>No location shared</span
					>
					<p v-if="event.note" class="text-sm text-ink-gray-7">“{{ event.note }}”</p>
				</div>
			</li>
		</ol>
	</BottomSheet>
</template>

<script setup>
// A teammate's day so far, for the Team screen: when they checked in and from where, each change of
// status, and when and where they ended the day (with the note they left). The server checks that the
// viewer may see this person (team.day).
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import { errorText, get } from "@/utils/api";
import { firstName, timeOf } from "@/utils/format";
import { accuracyText, mapUrl } from "@/utils/place";
import { statusOf } from "@/utils/status";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	user: { type: String, required: true },
	name: { type: String, default: "" },
});

const day = ref(null);
const loading = ref(false);
const error = ref("");
const events = computed(() => day.value?.events || []);

function title(event) {
	const mode = statusOf(event.work_mode).label;
	if (event.kind === "in") return event.work_mode ? `Checked in · ${mode}` : "Checked in";
	if (event.kind === "out") return "Ended the day";
	return `Changed to ${mode}`;
}

function iconTone(event) {
	if (event.kind === "in") return "bg-[oklch(95%_0.06_150)] text-[oklch(40%_0.12_150)]";
	if (event.kind === "out") return "bg-surface-gray-2 text-ink-gray-7";
	return "bg-brand-soft text-brand-ink";
}

watch(open, async (value) => {
	if (!value) return;
	loading.value = true;
	error.value = "";
	try {
		day.value = await get("sales_one.api.me.get_team_day", { user: props.user });
	} catch (e) {
		error.value = errorText(e, "Their day couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
});
</script>
