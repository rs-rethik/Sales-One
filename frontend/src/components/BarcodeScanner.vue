<template>
	<BottomSheet v-model="open" title="Scan a product">
		<div class="flex flex-col gap-3 px-5 pb-5">
			<p
				v-if="problem"
				role="alert"
				class="rounded-field bg-surface-amber-1 px-3 py-2.5 text-sm text-ink-amber-8"
			>
				{{ problem }}
			</p>
			<div v-else class="relative overflow-hidden rounded-card bg-black">
				<video ref="video" class="aspect-[4/3] w-full object-cover" playsinline muted />
				<span
					class="pointer-events-none absolute inset-x-10 top-1/2 h-0.5 -translate-y-1/2 bg-surface-green-5 shadow-[0_0_12px_var(--surface-green-5)]"
				/>
			</div>
			<p class="text-sm text-ink-gray-6">
				Point the camera at the QR code or barcode on the swatch card, hanger or sample
				book.
			</p>
		</div>
	</BottomSheet>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import { canScan } from "@/utils/scan";

const open = defineModel({ type: Boolean, default: false });
const emit = defineEmits(["code"]);
const video = ref(null);
const problem = ref("");
let stream = null;
let timer = null;

async function start() {
	problem.value = "";
	if (!canScan()) {
		problem.value =
			"This phone can't scan codes in the browser. Search for the product instead.";
		return;
	}
	try {
		stream = await navigator.mediaDevices.getUserMedia({
			video: { facingMode: "environment" },
		});
	} catch {
		problem.value =
			"The camera wasn't allowed. Allow it in the browser settings, or search instead.";
		return;
	}
	await nextTick();
	video.value.srcObject = stream;
	await video.value.play();
	const detector = new window.BarcodeDetector();
	timer = setInterval(async () => {
		const codes = await detector.detect(video.value).catch(() => []);
		if (codes[0]?.rawValue) {
			emit("code", codes[0].rawValue.trim());
			open.value = false;
		}
	}, 300);
}

function stop() {
	clearInterval(timer);
	stream?.getTracks().forEach((track) => track.stop());
	stream = null;
}

watch(open, (value) => (value ? start() : stop()));
onBeforeUnmount(stop);
</script>
