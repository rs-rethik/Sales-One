<template>
	<button
		type="button"
		class="panel flex w-full items-center gap-3 px-4 py-3.5 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
		@click="openSheet"
	>
		<span
			class="grid size-9 shrink-0 place-items-center rounded-field bg-surface-gray-2 text-ink-gray-7"
		>
			<LucideKeyRound class="size-5" aria-hidden="true" />
		</span>
		<span class="flex min-w-0 flex-1 flex-col">
			<span class="text-base font-medium text-ink-gray-9">Password</span>
			<span class="text-sm text-ink-gray-6">Change your login password</span>
		</span>
		<LucideChevronRight class="size-4 shrink-0 text-ink-gray-4" aria-hidden="true" />
	</button>

	<BottomSheet v-model="open" title="Change password">
		<form
			id="change-password"
			class="flex flex-col gap-4 px-5 pb-5 pt-2"
			@submit.prevent="save"
		>
			<!-- prove it's you: the current password, or this phone's finger or face -->
			<div
				v-if="proof === 'passkey'"
				class="flex items-center gap-3 rounded-field bg-surface-gray-1 px-3.5 py-3"
			>
				<LucideFingerprint class="size-5 shrink-0 text-brand-ink" aria-hidden="true" />
				<p class="min-w-0 flex-1 text-sm text-ink-gray-8">
					Your fingerprint or face confirms it's you when you save.
				</p>
				<button
					type="button"
					class="shrink-0 text-sm font-medium text-ink-gray-7 underline-offset-2 hover:underline"
					:disabled="busy"
					@click="useProof('password')"
				>
					Use password
				</button>
			</div>
			<FormField v-else v-slot="{ id }" label="Current password">
				<PasswordInput :id="id" v-model="oldPassword" :disabled="busy" />
				<button
					v-if="passkeyReady"
					type="button"
					class="flex items-center gap-1.5 self-start text-sm font-medium text-ink-gray-7 underline-offset-2 hover:underline"
					:disabled="busy"
					@click="useProof('passkey')"
				>
					<LucideFingerprint class="size-4" aria-hidden="true" />
					Use fingerprint or face instead
				</button>
			</FormField>

			<FormField v-slot="{ id }" label="New password">
				<PasswordInput
					:id="id"
					v-model="newPassword"
					autocomplete="new-password"
					:disabled="busy"
				/>
			</FormField>
			<FormField v-slot="{ id }" label="Type the new password again">
				<PasswordInput
					:id="id"
					v-model="repeat"
					autocomplete="new-password"
					:disabled="busy"
					:invalid="mismatch"
				/>
				<p v-if="mismatch" class="text-sm text-ink-red-7">
					The two new passwords don't match.
				</p>
			</FormField>

			<p
				v-if="error"
				role="alert"
				class="flex items-start gap-2 rounded-control bg-surface-red-1 px-3 py-2 text-sm text-ink-red-8"
			>
				<LucideCircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
				{{ error }}
			</p>
		</form>
		<template #footer>
			<div class="safe-bottom border-t border-outline-gray-1 px-4 py-3">
				<Button
					type="submit"
					form="change-password"
					variant="solid"
					size="lg"
					class="btn-lg w-full"
					:loading="busy"
					:disabled="!ready"
				>
					<template v-if="proof === 'passkey'" #prefix>
						<LucideFingerprint class="size-4" />
					</template>
					Change password
				</Button>
			</div>
		</template>
	</BottomSheet>
</template>

<script setup>
// On Profile: change the login password. The current password proves it's you, or, on a phone with
// fingerprint or face login, the finger or face (asked when saving).
import { Button } from "frappe-ui";
import { computed, ref } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import FormField from "@/components/FormField.vue";
import PasswordInput from "@/components/PasswordInput.vue";
import { errorText, post } from "@/utils/api";
import {
	NO_PASSKEY,
	canUsePasskeys,
	cancelled,
	confirmWithPasskey,
	passkeyHere,
} from "@/utils/passkey";
import { toast } from "@/utils/toast";

const open = ref(false);
const busy = ref(false);
const error = ref("");
const passkeyReady = ref(false);
const proof = ref("password"); // "password" or "passkey"
const oldPassword = ref("");
const newPassword = ref("");
const repeat = ref("");

const mismatch = computed(() => Boolean(repeat.value) && repeat.value !== newPassword.value);
const ready = computed(
	() =>
		Boolean(newPassword.value) &&
		repeat.value === newPassword.value &&
		(proof.value === "passkey" || Boolean(oldPassword.value))
);

async function openSheet() {
	oldPassword.value = newPassword.value = repeat.value = error.value = "";
	passkeyReady.value = Boolean(passkeyHere()) && (await canUsePasskeys());
	proof.value = passkeyReady.value ? "passkey" : "password";
	open.value = true;
}

function useProof(way) {
	proof.value = way;
	error.value = "";
}

async function save() {
	if (!ready.value || busy.value) return;
	error.value = "";
	busy.value = true;
	try {
		const params = { new_password: newPassword.value };
		if (proof.value === "passkey") params.credential = await confirmWithPasskey("password");
		else params.old_password = oldPassword.value;
		await post("sales_one.api.password.change_password", params);
		open.value = false;
		toast.success("Password changed");
	} catch (e) {
		if (cancelled(e)) return;
		if (e?.message === NO_PASSKEY) {
			// this phone's passkey was removed: only the password is left
			passkeyReady.value = false;
			proof.value = "password";
		}
		error.value = errorText(e, "The password couldn't be changed. Try again.");
	} finally {
		busy.value = false;
	}
}
</script>
