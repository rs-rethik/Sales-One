<template>
	<main class="safe-top safe-bottom flex min-h-0 flex-1 flex-col overflow-y-auto">
		<div class="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center gap-8 px-5 py-10">
			<div class="flex flex-col items-center gap-4 text-center">
				<BrandLogo class="size-14" />
				<div class="flex flex-col gap-1.5">
					<h1 class="text-2xl font-semibold tracking-tight text-ink-gray-9">
						Sign in to Sales One
					</h1>
					<p class="text-base text-ink-gray-6">Use the same login as the Pranera ERP.</p>
				</div>
			</div>

			<!-- a phone with a passkey: the fingerprint is asked for at once; the password is one tap away -->
			<div v-if="mode === 'passkey'" class="flex flex-col items-center gap-5">
				<button
					type="button"
					class="tap grid size-24 place-items-center rounded-full bg-brand-soft text-brand-ink transition-transform active:scale-95 disabled:opacity-60"
					:disabled="passkeyBusy"
					aria-label="Log in with fingerprint or face"
					@click="signInWithPasskey"
				>
					<LucideFingerprint class="size-12" aria-hidden="true" />
				</button>
				<p class="text-center text-base text-ink-gray-7">
					{{
						passkeyBusy
							? "Touch the sensor or look at your phone"
							: "Tap to log in with your fingerprint or face"
					}}
				</p>
				<p
					v-if="passkeyError"
					role="alert"
					class="flex w-full items-start gap-2 rounded-control bg-surface-red-1 px-3 py-2 text-sm text-ink-red-8"
				>
					<LucideCircleAlert class="mt-0.5 size-4 shrink-0" />
					{{ passkeyError }}
				</p>
				<div class="flex w-full flex-col gap-2 pt-2">
					<Button
						variant="solid"
						size="lg"
						class="btn-lg w-full"
						:loading="passkeyBusy"
						@click="signInWithPasskey"
					>
						Log in with fingerprint or face
					</Button>
					<Button variant="ghost" size="lg" class="btn-lg w-full" @click="usePassword">
						Log in with username and password
					</Button>
				</div>
			</div>

			<template v-else>
				<p
					v-if="passkeyError"
					role="alert"
					class="flex items-start gap-2 rounded-control bg-surface-red-1 px-3 py-2 text-sm text-ink-red-8"
				>
					<LucideCircleAlert class="mt-0.5 size-4 shrink-0" />
					{{ passkeyError }}
				</p>

				<form class="panel flex flex-col gap-4 p-5" novalidate @submit.prevent="signIn">
					<div class="flex flex-col gap-1.5">
						<label for="login-user" class="text-sm font-medium text-ink-gray-7"
							>Email or username</label
						>
						<input
							id="login-user"
							v-model="user"
							type="text"
							class="field"
							autocomplete="username"
							autocapitalize="none"
							spellcheck="false"
							placeholder="name@pranera.in"
							:disabled="busy"
						/>
					</div>
					<div class="flex flex-col gap-1.5">
						<div class="flex items-center justify-between">
							<label for="login-password" class="text-sm font-medium text-ink-gray-7"
								>Password</label
							>
							<a
								href="/login#forgot"
								class="text-sm text-ink-gray-6 hover:text-ink-gray-9 hover:underline"
							>
								Forgot password?
							</a>
						</div>
						<div class="relative">
							<input
								id="login-password"
								v-model="password"
								:type="showPassword ? 'text' : 'password'"
								class="field pr-11"
								autocomplete="current-password"
								:disabled="busy"
							/>
							<button
								type="button"
								class="absolute right-0 top-0 grid size-11 place-items-center text-ink-gray-5 hover:text-ink-gray-8"
								:aria-label="showPassword ? 'Hide password' : 'Show password'"
								@click="showPassword = !showPassword"
							>
								<LucideEyeOff v-if="showPassword" class="size-4" />
								<LucideEye v-else class="size-4" />
							</button>
						</div>
					</div>

					<p
						v-if="error"
						role="alert"
						class="flex items-start gap-2 rounded-control bg-surface-red-1 px-3 py-2 text-sm text-ink-red-8"
					>
						<LucideCircleAlert class="mt-0.5 size-4 shrink-0" />
						{{ error }}
					</p>

					<Button
						type="submit"
						variant="solid"
						size="lg"
						class="w-full btn-lg"
						:loading="busy"
						>Sign in</Button
					>
				</form>
				<Button
					v-if="passkeyReady"
					variant="ghost"
					size="lg"
					class="btn-lg w-full"
					@click="mode = 'passkey'"
				>
					<template #prefix><LucideFingerprint class="size-5" /></template>
					Use fingerprint or face
				</Button>
			</template>
		</div>
	</main>
</template>

<script setup>
import { Button } from "frappe-ui";
import { onMounted, ref } from "vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { errorText, post } from "@/utils/api";
import { takeNext } from "@/router";
import { markJustLoggedIn } from "@/utils/applock";
import { forgetStart } from "@/utils/back";
import {
	canUsePasskeys,
	cancelled,
	logInWithPasskey,
	offerAfterLogin,
	passkeyHere,
	takePasswordChoice,
} from "@/utils/passkey";

const user = ref("");
const password = ref("");
const showPassword = ref(false);
const busy = ref(false);
const error = ref("");
const passkeyBusy = ref(false);
const passkeyError = ref("");
// "passkey" on a phone with one, unless the person just chose their password; else "form"
const mode = ref(passkeyHere() && !takePasswordChoice() ? "passkey" : "form");
const passkeyReady = ref(false);
let passkeys = false;

onMounted(async () => {
	passkeys = await canUsePasskeys();
	passkeyReady.value = passkeys && Boolean(passkeyHere());
	if (!passkeyReady.value) mode.value = "form";
	else if (mode.value === "passkey") signInWithPasskey();
});

function usePassword() {
	passkeyError.value = "";
	mode.value = "form";
}

// A full load gets the signed-in boot data and a fresh CSRF token. It replaces the login
// page, so the phone's Back leaves the app instead of returning to it.
function enter() {
	markJustLoggedIn();
	forgetStart();
	window.location.replace(takeNext());
}

async function signInWithPasskey() {
	passkeyError.value = "";
	passkeyBusy.value = true;
	try {
		await logInWithPasskey();
		enter();
	} catch (e) {
		passkeyBusy.value = false;
		if (cancelled(e)) return;
		passkeyError.value = errorText(e, "That didn't work. Try again, or use your password.");
		// this phone's passkey is gone on the server: only the password is left
		passkeyReady.value = Boolean(passkeyHere());
		if (!passkeyReady.value) mode.value = "form";
	}
}

async function signIn() {
	error.value = "";
	if (!user.value.trim() || !password.value) {
		error.value = "Enter your email or username and your password.";
		return;
	}
	busy.value = true;
	try {
		const response = await post("login", { usr: user.value.trim(), pwd: password.value });
		// Two-factor login and forced password resets have their own screens in Frappe.
		if (response?.verification || response?.message === "Password Reset") {
			window.location.replace("/login?redirect-to=/sales/chat");
			return;
		}
		if (passkeys) offerAfterLogin();
		enter();
	} catch (e) {
		const wrong = "Wrong email, username or password. Check them and try again.";
		error.value = /invalid login/i.test(errorText(e, "")) ? wrong : errorText(e, wrong);
		busy.value = false;
	}
}
</script>
