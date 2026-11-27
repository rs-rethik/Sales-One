<template>
	<section class="panel flex flex-col gap-3 p-4" aria-live="polite">
		<div class="flex items-start gap-3">
			<span
				class="grid size-10 shrink-0 place-items-center rounded-field"
				:class="look.icon"
			>
				<LucideLoaderCircle v-if="status === 'locating'" class="size-5 animate-spin" />
				<LucideMapPin v-else-if="status === 'found'" class="size-5" />
				<LucideMapPinOff v-else class="size-5" />
			</span>
			<div class="flex min-w-0 flex-1 flex-col gap-0.5">
				<p class="text-base font-medium text-ink-gray-9">{{ look.title }}</p>
				<p class="text-sm text-ink-gray-6">{{ look.detail }}</p>
			</div>
			<Button
				v-if="status !== 'locating'"
				variant="ghost"
				class="tap shrink-0"
				aria-label="Find my location again"
				@click="find"
			>
				<template #icon><LucideRefreshCw class="size-4" /></template>
			</Button>
		</div>

		<p
			v-if="status === 'found' && lowAccuracy"
			class="flex items-start gap-2 rounded-control bg-surface-amber-1 px-3 py-2 text-sm text-ink-amber-8"
		>
			<LucideTriangleAlert class="mt-0.5 size-4 shrink-0" />
			Your location is only accurate to {{ model.accuracy }} m. Step outside or near a window
			and tap refresh for a better fix.
		</p>
		<a
			v-if="status === 'found'"
			:href="mapsLink(model)"
			target="_blank"
			rel="noopener"
			class="tap flex items-center gap-1.5 self-start text-sm text-ink-gray-7 underline-offset-4 hover:underline"
		>
			<LucideExternalLink class="size-3.5" />
			See it on the map
		</a>

		<p
			v-if="optional && (status === 'error' || status === 'denied')"
			class="flex items-start gap-2 rounded-control bg-surface-amber-1 px-3 py-2 text-sm text-ink-amber-8"
		>
			<LucideFlaskConical class="mt-0.5 size-4 shrink-0" />
			Location is optional on this test site, so you can go ahead without it.
		</p>
		<ol
			v-else-if="status === 'denied'"
			class="flex list-decimal flex-col gap-1 rounded-control bg-surface-gray-2 py-2.5 pl-8 pr-3 text-sm text-ink-gray-7"
		>
			<li>Tap the lock or settings icon next to the address bar.</li>
			<li>Set Location to Allow for this site.</li>
			<li>Come back and tap Try again.</li>
		</ol>
		<Button v-if="status === 'error' || status === 'denied'" class="self-start" @click="find">
			<template #prefix><LucideLocateFixed class="size-4" /></template>
			Try again
		</Button>
	</section>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, onMounted, ref } from "vue";
import { locate, LOW_ACCURACY_METRES, mapsLink } from "@/utils/location";

// The phone's position for a check-in. v-model holds { latitude, longitude, accuracy } once found.
const model = defineModel({ type: Object, default: null });
// On a test site the check-in may go ahead without a location (site config sales_one_location_optional).
defineProps({ optional: { type: Boolean, default: false } });

const status = ref("locating"); // locating | found | denied | error
const errorKind = ref("");

const lowAccuracy = computed(() => model.value?.accuracy > LOW_ACCURACY_METRES);

const ERRORS = {
	insecure:
		"Location works only on a secure (https) address. Open Sales One from its https link.",
	unsupported: "This browser can't share a location. Open Sales One in Chrome or Safari.",
	unavailable: "Your phone couldn't work out where you are. Turn on GPS and try again.",
	timeout: "Finding your location took too long. Check that GPS is on and try again.",
};

const look = computed(() => {
	if (status.value === "locating") {
		return {
			icon: "bg-surface-gray-2 text-ink-gray-6",
			title: "Finding where you are…",
			detail: "Allow location if your phone asks.",
		};
	}
	if (status.value === "found") {
		return {
			icon: "bg-surface-green-2 text-ink-green-7",
			title: "Location found",
			detail: `Accurate to ${model.value.accuracy} m`,
		};
	}
	if (status.value === "denied") {
		return {
			icon: "bg-surface-red-2 text-ink-red-7",
			title: "Location is blocked",
			detail: "Sales One needs your location to start and end your day.",
		};
	}
	return {
		icon: "bg-surface-red-2 text-ink-red-7",
		title: "Couldn't find your location",
		detail: ERRORS[errorKind.value] || ERRORS.unavailable,
	};
});

async function find() {
	status.value = "locating";
	model.value = null;
	try {
		model.value = await locate();
		status.value = "found";
	} catch (error) {
		errorKind.value = error?.kind || "unavailable";
		status.value = errorKind.value === "denied" ? "denied" : "error";
	}
}

onMounted(find);
</script>
