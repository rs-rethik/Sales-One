<template>
	<PageBody
		title="Notification settings"
		back="Notifications"
		:back-to="{ name: 'Notifications' }"
		:width="isRoomy ? 'lg' : 'sm'"
	>
		<div class="form-page">
			<div class="form-columns form-even">
				<div>
					<section class="panel flex flex-col">
						<label class="flex items-center gap-3 px-4 py-3.5">
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="text-base font-medium text-ink-gray-9"
									>Phone notifications</span
								>
								<span class="text-sm text-ink-gray-6">{{ phoneHint }}</span>
							</span>
							<Switch
								:model-value="notes.device === 'on'"
								:disabled="
									busy || ['unsupported', 'install'].includes(notes.device)
								"
								aria-label="Phone notifications"
								@update:model-value="togglePhone"
							/>
						</label>

						<!-- iPhone: notifications work only in the app on the home screen, so that comes first -->
						<div
							v-if="notes.device === 'install'"
							class="flex flex-col gap-3 border-t border-outline-gray-1 px-4 py-4"
						>
							<p class="text-base font-medium text-ink-gray-9">
								First, add Sales One to your home screen
							</p>
							<ol class="flex flex-col gap-2.5">
								<li
									v-for="(step, i) in IPHONE_INSTALL"
									:key="step"
									class="flex items-start gap-3"
								>
									<span
										class="grid size-6 shrink-0 place-items-center rounded-full bg-surface-gray-2 text-sm font-semibold tabular-nums text-ink-gray-8"
										>{{ i + 1 }}</span
									>
									<span class="text-base text-ink-gray-8">{{ step }}</span>
								</li>
							</ol>
							<p class="text-sm text-ink-gray-6">
								An iPhone sends notifications only to apps on the home screen. It
								needs iOS 16.4 or later.
							</p>
						</div>

						<div
							v-else-if="notes.device === 'blocked'"
							class="flex flex-col gap-3 border-t border-outline-gray-1 px-4 py-4"
						>
							<p class="text-base font-medium text-ink-gray-9">
								Notifications are blocked for Sales One on this {{ deviceWord }}
							</p>
							<ol class="flex flex-col gap-2.5">
								<li
									v-for="(step, i) in unblockSteps"
									:key="step"
									class="flex items-start gap-3"
								>
									<span
										class="grid size-6 shrink-0 place-items-center rounded-full bg-surface-gray-2 text-sm font-semibold tabular-nums text-ink-gray-8"
										>{{ i + 1 }}</span
									>
									<span class="text-base text-ink-gray-8">{{ step }}</span>
								</li>
							</ol>
						</div>

						<div
							v-else-if="notes.device === 'on'"
							class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3"
						>
							<span class="min-w-0 flex-1 text-sm text-ink-gray-6">{{
								testNote || "Check that this phone gets them."
							}}</span>
							<Button :loading="testing" @click="test">Send a test</Button>
						</div>
					</section>

					<!-- Android and computers: installing is optional, but the app then opens like any other -->
					<section v-if="canInstall" class="panel flex items-center gap-3 px-4 py-3.5">
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="text-base font-medium text-ink-gray-9"
								>Install Sales One</span
							>
							<span class="text-sm text-ink-gray-6"
								>It opens from your home screen, and a notification opens it
								directly.</span
							>
						</span>
						<Button @click="install">Install</Button>
					</section>
				</div>
				<div>
					<section class="panel flex flex-col">
						<h2 class="px-4 pb-1 pt-3.5 text-base font-semibold text-ink-gray-9">
							Tell me about
						</h2>
						<label
							v-for="kind in KINDS"
							:key="kind.key"
							class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
						>
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="text-base text-ink-gray-9">{{ kind.label }}</span>
								<span class="text-sm text-ink-gray-6">{{ kind.hint }}</span>
							</span>
							<Switch
								:model-value="Boolean(notes.settings[kind.key])"
								:disabled="busy"
								:aria-label="kind.label"
								@update:model-value="(value) => choose(kind.key, value)"
							/>
						</label>
					</section>

					<p class="px-1 text-sm text-ink-gray-6">
						On a locked screen a notification shows what happened and the customer's
						name. It never shows a phone number, an amount or the text of a message.
					</p>
				</div>
			</div>
		</div>
	</PageBody>
</template>

<script setup>
import { Button, Switch } from "frappe-ui";
import { computed, onBeforeUnmount, ref } from "vue";
import PageBody from "@/components/PageBody.vue";
import {
	installPrompt,
	isInstalled,
	notes,
	platform,
	saveChoice,
	sendTest,
	turnOffPhone,
	turnOnPhone,
} from "@/notifications";
import { isRoomy } from "@/desktop";
import { errorText } from "@/utils/api";
import { toast } from "@/utils/toast";

const KINDS = [
	{ key: "lead_assigned", label: "New lead", hint: "A lead is assigned to you" },
	{ key: "deal_assigned", label: "New deal", hint: "A deal is assigned to you" },
	{
		key: "reassigned",
		label: "Given by someone else",
		hint: "A lead or deal moves to you from another person",
	},
	{
		key: "new_message",
		label: "New message",
		hint: "A customer writes on WhatsApp about your lead or deal",
	},
];
const IPHONE_INSTALL = [
	"Open Sales One in Safari.",
	"Tap the Share button, then Add to Home Screen.",
	"Open Sales One from your home screen and come back to this page.",
];
const UNBLOCK = {
	iPhone: [
		"Open the Settings app, then Notifications.",
		"Tap Sales One and turn on Allow Notifications.",
		"Come back here and turn Phone notifications on.",
	],
	Android: [
		"Press and hold the Sales One icon, then tap App info (or tap the lock beside the address in Chrome).",
		"Tap Notifications and allow them.",
		"Come back here and turn Phone notifications on.",
	],
	Computer: [
		"Click the lock or settings icon beside the address.",
		"Set Notifications to Allow.",
		"Reload this page and turn Phone notifications on.",
	],
};

const device = platform();
const deviceWord = device === "Computer" ? "computer" : "phone";
const unblockSteps = UNBLOCK[device];
const busy = ref(false);
const testing = ref(false);
const testNote = ref("");

const phoneHint = computed(
	() =>
		({
			on: `On for this ${deviceWord}. They arrive when Sales One is closed and the screen is off.`,
			off: "Get them when Sales One is closed and the screen is off.",
			blocked: `Blocked in this ${deviceWord}'s settings.`,
			install: "Needs Sales One on your home screen.",
			unsupported: notes.canPush
				? "This browser can't show notifications."
				: "Not set up on this site yet. Ask your administrator.",
		}[notes.device])
);

async function togglePhone(on) {
	busy.value = true;
	testNote.value = "";
	try {
		if (on) await turnOnPhone();
		else await turnOffPhone();
	} catch (e) {
		toast.error(errorText(e, "Phone notifications couldn't be changed. Try again."));
	} finally {
		busy.value = false;
	}
}

async function choose(key, value) {
	busy.value = true;
	try {
		await saveChoice(key, value);
	} catch (e) {
		toast.error(errorText(e, "That choice wasn't saved. Try again."));
	} finally {
		busy.value = false;
	}
}

async function test() {
	testing.value = true;
	try {
		const result = await sendTest();
		testNote.value =
			result.status === "Sent"
				? "Sent. Lock the screen or leave the app to see it arrive."
				: `Not sent: ${result.detail || "no device could be reached"}.`;
	} catch (e) {
		testNote.value = errorText(e, "The test couldn't be sent. Try again.");
	} finally {
		testing.value = false;
	}
}

// the browser's own install offer, when it made one (Android and desktop Chrome)
const canInstall = computed(() => Boolean(installPrompt.value) && !isInstalled());
async function install() {
	const offer = installPrompt.value;
	installPrompt.value = null;
	await offer.prompt();
}
onBeforeUnmount(() => (testNote.value = ""));
</script>
