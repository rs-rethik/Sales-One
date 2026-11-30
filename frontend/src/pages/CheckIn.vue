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
						v-if="!locked"
						class="flex items-center gap-2 self-start rounded-full border border-outline-gray-1 bg-surface-base py-1 pl-2.5 pr-3.5 text-sm"
					>
						<LucideClock class="size-4 text-ink-gray-6" />
						<span class="font-medium tabular-nums text-ink-gray-9">{{ clock }}</span>
						<span class="text-ink-gray-6">{{
							ended ? "Start your day again" : "Start your day"
						}}</span>
					</div>
				</div>

				<!-- the day is over: Sales One stays closed, Pranera Connect stays open -->
				<section v-if="locked" class="panel flex flex-col items-start gap-4 p-5">
					<span
						class="grid size-12 place-items-center rounded-full bg-brand-soft text-brand-ink"
					>
						<LucideMoon class="size-6" />
					</span>
					<div class="flex flex-col gap-1">
						<h2 class="text-xl font-bold text-ink-gray-9">Your day has ended</h2>
						<p class="text-base text-ink-gray-6">
							You ended it at {{ timeOf(attendance.ended_at) }}. Sales One opens
							again when you start your day.
							<template v-if="boot.has_inbox">
								Pranera Connect stays open for your WhatsApp chats.</template
							>
						</p>
					</div>
					<button
						type="button"
						class="text-base font-semibold text-brand-ink hover:underline"
						@click="restarting = true"
					>
						Ended by mistake? Start my day again
					</button>
				</section>

				<LocationCard v-else v-model="location" :optional="!boot.location_required" />
			</div>
		</main>

		<footer
			v-if="!locked || boot.has_inbox"
			class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base"
		>
			<div class="mx-auto flex w-full max-w-lg flex-col gap-2 px-4 py-3">
				<a
					v-if="locked && boot.has_inbox"
					href="/whatsapp/today"
					class="flex h-11 w-full items-center justify-center gap-2 rounded-pill bg-brand text-base font-semibold text-white hover:bg-surface-gray-9"
					@click.prevent="openConnect('/today', $event)"
				>
					<LucideMessageCircle class="size-5" /> Open Pranera Connect
				</a>
				<template v-if="!locked">
					<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
					<p v-else-if="waitingFor" class="text-sm text-ink-gray-6">{{ waitingFor }}</p>
				</template>
				<Button
					v-if="!locked"
					variant="solid"
					size="lg"
					class="w-full btn-lg"
					:disabled="!!waitingFor"
					:loading="busy"
					@click="start"
				>
					{{ ended ? "Start my day again" : "Start my day" }}
				</Button>
				<button
					v-if="ended && restarting"
					type="button"
					class="h-10 text-sm font-medium text-ink-gray-6 hover:text-ink-gray-9"
					@click="restarting = false"
				>
					Not now
				</button>
			</div>
		</footer>
	</div>
</template>

<script setup>
import { Button } from "frappe-ui";
import { toast } from "@/utils/toast";
import dayjs from "dayjs";
import { computed, onBeforeUnmount, ref } from "vue";
import { useRouter } from "vue-router";
import AppHeader from "@/components/AppHeader.vue";
import LocationCard from "@/components/LocationCard.vue";
import { boot } from "@/boot";
import { attendance, startDay } from "@/attendance";
import { openConnect } from "@/utils/connect";
import { errorText } from "@/utils/api";
import { firstName, greeting, timeOf } from "@/utils/format";
import { deviceTime, newClientId } from "@/utils/location";

const router = useRouter();

const now = ref(dayjs());
const timer = setInterval(() => (now.value = dayjs()), 15000);
onBeforeUnmount(() => clearInterval(timer));

const today = computed(() => now.value.format("dddd, D MMMM"));
const clock = computed(() => now.value.format("h:mm A"));

// After End day this screen is the app's only screen: it says so, offers Pranera Connect, and lets
// someone who ended by mistake start again (a second check-in, so the gap stays on record).
const ended = computed(() => attendance.state === "ended");
const restarting = ref(false);
const locked = computed(() => ended.value && !restarting.value);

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
