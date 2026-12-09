<template>
	<div
		v-if="appLock.locked"
		class="safe-top safe-bottom fixed inset-0 z-[200] flex flex-col bg-surface-base"
		role="dialog"
		aria-modal="true"
		aria-labelledby="app-lock-title"
	>
		<div
			class="mx-auto flex w-full max-w-sm flex-1 flex-col items-center justify-center gap-6 px-6"
		>
			<BrandLogo class="size-14" />
			<div class="flex flex-col gap-1.5 text-center">
				<h1
					id="app-lock-title"
					class="text-2xl font-semibold tracking-tight text-ink-gray-9"
				>
					Sales One is locked
				</h1>
				<p class="text-base text-ink-gray-6">Unlock with your fingerprint or face.</p>
			</div>
			<button
				type="button"
				class="tap grid size-20 place-items-center rounded-full bg-brand-soft text-brand-ink transition-transform active:scale-95 disabled:opacity-60"
				:disabled="busy"
				aria-label="Unlock with fingerprint or face"
				@click="unlock"
			>
				<LucideFingerprint class="size-10" aria-hidden="true" />
			</button>
			<p v-if="error" role="alert" class="text-center text-sm text-ink-red-7">{{ error }}</p>
		</div>
		<div class="flex flex-col gap-2 px-6 pb-6">
			<Button
				variant="solid"
				size="lg"
				class="btn-lg w-full"
				:loading="busy"
				@click="unlock"
			>
				Unlock
			</Button>
			<Button
				variant="ghost"
				size="lg"
				class="btn-lg w-full"
				:disabled="busy"
				@click="usePassword"
			>
				Log in with password instead
			</Button>
		</div>
	</div>
</template>

<script setup>
// The lock screen of app lock (utils/applock.js): it covers the app until the phone's fingerprint or
// face unlocks it. It asks the phone at once when it appears; the button asks again.
import { Button } from "frappe-ui";
import { ref, watch } from "vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { errorText } from "@/utils/api";
import { appLock, turnOffAppLock } from "@/utils/applock";
import { NO_PASSKEY, cancelled, choosePassword, unlockWithPasskey } from "@/utils/passkey";
import { logOut } from "@/utils/session";

const busy = ref(false);
const error = ref("");

async function unlock() {
	if (busy.value) return;
	error.value = "";
	busy.value = true;
	try {
		await unlockWithPasskey();
		appLock.locked = false;
	} catch (e) {
		if (!cancelled(e))
			error.value =
				e?.message === NO_PASSKEY
					? NO_PASSKEY
					: errorText(e, "That didn't work. Try again.");
	} finally {
		busy.value = false;
	}
}

// the way out when the finger or face won't do: log out, and the lock goes with the session
function usePassword() {
	turnOffAppLock();
	choosePassword();
	logOut();
}

watch(
	() => appLock.locked,
	(locked) => {
		if (locked) unlock();
	},
	{ immediate: true }
);
</script>
