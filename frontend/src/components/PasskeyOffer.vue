<template>
	<BottomSheet v-model="open" title="Log in faster next time">
		<div class="flex flex-col items-center gap-4 px-5 pb-5 pt-2 text-center">
			<span
				class="grid size-16 place-items-center rounded-full bg-brand-soft text-brand-ink"
			>
				<LucideFingerprint class="size-8" aria-hidden="true" />
			</span>
			<p class="text-base text-ink-gray-8">
				Use this phone's fingerprint or face instead of typing your password.
			</p>
			<p class="text-sm text-ink-gray-6">
				Your fingerprint and face stay on the phone. You can turn this off on the Me page.
			</p>
			<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
		</div>
		<template #footer>
			<div class="safe-bottom flex flex-col gap-2 border-t border-outline-gray-1 px-4 py-3">
				<Button
					variant="solid"
					size="lg"
					class="btn-lg w-full"
					:loading="busy"
					@click="add"
				>
					Use fingerprint or face
				</Button>
				<Button
					variant="ghost"
					size="lg"
					class="btn-lg w-full"
					:disabled="busy"
					@click="open = false"
				>
					Not now
				</Button>
			</div>
		</template>
	</BottomSheet>
</template>

<script setup>
// Right after a password login, once per phone: offer to log in with fingerprint or face next time.
import { Button } from "frappe-ui";
import { onMounted, ref } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import { toast } from "@/utils/toast";
import { errorText } from "@/utils/api";
import { addPasskey, canUsePasskeys, cancelled, markAsked, takeOffer } from "@/utils/passkey";

const open = ref(false);
const busy = ref(false);
const error = ref("");

onMounted(async () => {
	if (!takeOffer() || !(await canUsePasskeys())) return;
	markAsked();
	open.value = true;
});

async function add() {
	error.value = "";
	busy.value = true;
	try {
		await addPasskey();
		open.value = false;
		toast.success("Next time, log in with your fingerprint or face");
	} catch (e) {
		if (!cancelled(e)) error.value = errorText(e, "That didn't work. Try again.");
	} finally {
		busy.value = false;
	}
}
</script>
