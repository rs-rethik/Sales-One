<template>
	<section class="panel flex flex-col">
		<label class="flex items-center gap-3 px-4 py-3.5">
			<span
				class="grid size-9 shrink-0 place-items-center rounded-field bg-surface-gray-2 text-ink-gray-7"
			>
				<LucideLockKeyhole class="size-5" aria-hidden="true" />
			</span>
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="text-base font-medium text-ink-gray-9">App lock</span>
				<span class="text-sm text-ink-gray-6">{{ hint }}</span>
			</span>
			<Switch
				:model-value="Boolean(appLock.settings)"
				:disabled="busy || !usable"
				aria-label="App lock"
				@update:model-value="toggle"
			/>
		</label>
		<div
			v-if="appLock.settings"
			class="flex flex-col gap-2 border-t border-outline-gray-1 px-4 py-3.5"
		>
			<p id="lock-after" class="text-sm font-medium text-ink-gray-7">Lock when away</p>
			<div class="flex flex-wrap gap-2" role="radiogroup" aria-labelledby="lock-after">
				<button
					v-for="option in LOCK_AFTER"
					:key="option.value"
					type="button"
					role="radio"
					:aria-checked="appLock.settings.after === option.value"
					class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors"
					:class="
						appLock.settings.after === option.value
							? 'border-transparent bg-brand-soft text-brand-ink'
							: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2'
					"
					@click="turnOnAppLock(option.value)"
				>
					{{ option.label }}
				</button>
			</div>
		</div>
	</section>
</template>

<script setup>
// On Me: app lock on this phone. Turning it on asks for the finger or face once, so it is known to
// work before the app first locks; a phone without a passkey gets one then.
import { Switch } from "frappe-ui";
import { computed, onMounted, ref } from "vue";
import { toast } from "@/utils/toast";
import { errorText } from "@/utils/api";
import { LOCK_AFTER, appLock, turnOffAppLock, turnOnAppLock } from "@/utils/applock";
import {
	NO_PASSKEY,
	addPasskey,
	canUsePasskeys,
	cancelled,
	forgetHere,
	passkeyHere,
	unlockWithPasskey,
} from "@/utils/passkey";

const emit = defineEmits(["added"]);
const usable = ref(false);
const busy = ref(false);

const hint = computed(() => {
	if (!usable.value) return "This phone or browser can't use fingerprint or face";
	return appLock.settings
		? "Opening Sales One asks for your fingerprint or face"
		: "Ask for your fingerprint or face when Sales One opens";
});

async function toggle(on) {
	if (!on) {
		turnOffAppLock();
		return;
	}
	busy.value = true;
	try {
		await checkFingerprint();
		turnOnAppLock();
		toast.success("App lock is on");
	} catch (e) {
		if (!cancelled(e)) toast.error("App lock wasn't turned on", errorText(e));
	} finally {
		busy.value = false;
	}
}

// this phone's passkey, if the server still has it; else a new one
async function checkFingerprint() {
	if (passkeyHere()) {
		try {
			await unlockWithPasskey();
			return;
		} catch (e) {
			if (e?.message !== NO_PASSKEY) throw e;
			forgetHere();
		}
	}
	emit("added", await addPasskey());
}

onMounted(async () => {
	usable.value = await canUsePasskeys();
});
</script>
