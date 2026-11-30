<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<AppHeader :show-search="false" />
		<main class="min-h-0 flex-1 overflow-y-auto">
			<div class="mx-auto flex w-full max-w-lg flex-col gap-6 px-4 pb-6 pt-2">
				<div class="flex flex-col gap-3">
					<div class="flex flex-col gap-1">
						<p class="text-sm text-ink-gray-6">{{ today }}</p>
						<h1
							class="text-display font-semibold leading-tight tracking-tight text-ink-gray-9"
						>
							{{ greeting(now) }}, {{ firstName(boot.full_name) }}
						</h1>
					</div>
					<div
						class="flex items-center gap-2 self-start rounded-full border border-outline-gray-1 bg-surface-base py-1 pl-2.5 pr-3.5 text-sm"
					>
						<LucideClock class="size-4 text-ink-gray-6" />
						<span class="font-medium tabular-nums text-ink-gray-9">{{ clock }}</span>
						<span class="text-ink-gray-6">Start your day</span>
					</div>
				</div>

				<LocationCard v-model="location" :optional="!boot.location_required" />
			</div>
		</main>

		<footer class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base">
			<div class="mx-auto flex w-full max-w-lg flex-col gap-2 px-4 py-3">
				<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
				<p v-else-if="waitingFor" class="text-sm text-ink-gray-6">{{ waitingFor }}</p>
				<Button
					variant="solid"
					size="lg"
					class="w-full btn-lg"
					:disabled="!!waitingFor"
					:loading="busy"
					@click="start"
				>
					Start my day
				</Button>
			</div>
		</footer>
	</div>
</template>

<script setup>
import { Button, Textarea } from "frappe-ui";
import { toast } from "@/utils/toast";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, ref } from "vue";
import { useRouter } from "vue-router";
import AppHeader from "@/components/AppHeader.vue";
import LocationCard from "@/components/LocationCard.vue";
import { boot } from "@/boot";
import { startDay } from "@/attendance";
import { errorText } from "@/utils/api";
import { firstName, greeting, timeOf } from "@/utils/format";
import { deviceTime, newClientId } from "@/utils/location";

const router = useRouter();

const now = ref(dayjs());
const timer = setInterval(() => (now.value = dayjs()), 15000);
onBeforeUnmount(() => clearInterval(timer));

const today = computed(() => now.value.format("dddd, D MMMM"));
const clock = computed(() => now.value.format("h:mm A"));

const location = ref(null);
const busy = ref(false);
const error = ref("");
// One id for this screen: tapping again after a dropped connection doesn't start the day twice.
const clientId = newClientId();

const waitingFor = computed(() => {
	if (!location.value && boot.location_required)
		return "Your location is needed to start the day.";
	return "";
});

async function start() {
	if (waitingFor.value) return;
	busy.value = true;
	error.value = "";
	try {
		const state = await startDay({
			location: { ...(location.value || {}), device_time: deviceTime() },
			client_id: clientId,
		});
		toast.success(`You're on duty from ${timeOf(state.since)}`);
		router.replace({ name: "Today" });
	} catch (e) {
		error.value = errorText(
			e,
			"Your day couldn't be started. Check your connection and try again."
		);
	} finally {
		busy.value = false;
	}
}
</script>
