<template>
	<BottomSheet v-model="open" title="Send your location">
		<div class="flex flex-col gap-4 px-5 pb-5">
			<p
				v-if="state === 'finding'"
				class="flex items-center gap-3 text-base text-ink-gray-7"
			>
				<LucideLoaderCircle class="size-5 animate-spin" />
				Finding where you are…
			</p>
			<p v-else-if="state === 'failed'" class="text-base text-ink-gray-8">{{ failText }}</p>
			<div v-else-if="place" class="flex items-start gap-3">
				<span
					class="grid size-12 shrink-0 place-items-center rounded-full bg-wa-green text-white"
				>
					<LucideMapPin class="size-6" />
				</span>
				<div class="flex min-w-0 flex-col gap-0.5">
					<p class="text-base font-medium text-ink-gray-9">Your current location</p>
					<p class="text-sm tabular-nums text-ink-gray-6">
						{{ place.latitude.toFixed(5) }}, {{ place.longitude.toFixed(5) }} ·
						accurate to {{ place.accuracy }} m
					</p>
					<a
						:href="mapsLink(place)"
						target="_blank"
						rel="noopener"
						class="text-sm text-wa-green-deep underline"
						>Check it on Google Maps</a
					>
				</div>
			</div>
			<p class="text-sm text-ink-gray-6">
				The customer gets a Google Maps link to this place.
			</p>
			<div class="flex gap-2">
				<Button v-if="state === 'failed'" class="flex-1" size="lg" @click="find">
					Try again
				</Button>
				<button
					v-else
					type="button"
					class="h-11 flex-1 rounded-full bg-wa-green text-base font-medium text-white disabled:opacity-50"
					:disabled="!place || sending"
					@click="send"
				>
					{{ sending ? "Sending…" : "Send this location" }}
				</button>
			</div>
		</div>
	</BottomSheet>
</template>

<script setup>
// Send the phone's position as a Google Maps link. A real WhatsApp location pin needs Pranera
// Connect to send one; until then the link opens the same place.
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import { locate, mapsLink } from "@/utils/location";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({ send: { type: Function, required: true } });

const state = ref("finding");
const reason = ref("");
const place = ref(null);
const sending = ref(false);

const failText = computed(
	() =>
		({
			denied: "Location is turned off for Sales One. Allow it in the browser's settings, then try again.",
			insecure: "Location works only over https.",
			unsupported: "This browser can't share a location.",
			timeout: "Finding your location took too long. Try again in the open.",
		}[reason.value] || "Your location couldn't be found. Try again.")
);

async function find() {
	state.value = "finding";
	place.value = null;
	try {
		place.value = await locate();
		state.value = "found";
	} catch (e) {
		reason.value = e?.kind || "";
		state.value = "failed";
	}
}

async function send() {
	sending.value = true;
	const sent = await props.send(`📍 My location: ${mapsLink(place.value)}`);
	sending.value = false;
	if (sent) open.value = false;
}

watch(open, (now) => now && find());
</script>
