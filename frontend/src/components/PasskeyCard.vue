<template>
	<SectionCard
		title="Fingerprint or face login"
		:subtitle="
			rows.length ? 'No password needed on these' : 'Log in with a touch, no password'
		"
	>
		<template v-if="usable && !hasHere" #actions>
			<Button :loading="adding" @click="add">
				<template #prefix><LucideFingerprint class="size-4" /></template>
				Add this phone
			</Button>
		</template>
		<ul v-if="rows.length" class="flex flex-col">
			<li
				v-for="row in rows"
				:key="row.name"
				class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3"
			>
				<span
					class="grid size-9 shrink-0 place-items-center rounded-field bg-surface-gray-2 text-ink-gray-7"
				>
					<LucideSmartphone class="size-5" aria-hidden="true" />
				</span>
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="truncate text-base text-ink-gray-9">
						{{ row.device }}
						<span
							v-if="row.credential_id === here"
							class="ml-1 rounded-full bg-brand-soft px-2 py-0.5 text-xs font-semibold text-brand-ink"
							>This phone</span
						>
					</span>
					<span class="truncate text-sm text-ink-gray-6">{{ usedText(row) }}</span>
				</span>
				<Button
					:variant="confirming === row.name ? 'solid' : 'ghost'"
					:theme="confirming === row.name ? 'red' : 'gray'"
					:loading="removing === row.name"
					:aria-label="`Remove ${row.device}`"
					@click="remove(row)"
				>
					<template v-if="confirming === row.name">Remove</template>
					<LucideTrash2 v-else class="size-4" />
				</Button>
			</li>
		</ul>
		<p v-else-if="loaded" class="px-4 pb-3.5 text-sm text-ink-gray-6">
			{{
				usable
					? "Add this phone, then log in with its fingerprint or face."
					: "This phone or browser can't log in with fingerprint or face."
			}}
		</p>
	</SectionCard>
</template>

<script setup>
// On Me: the devices that log the user in with fingerprint or face, adding this phone, and removing one
// (a lost phone). Removing asks once more with a second tap.
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, onMounted, ref } from "vue";
import SectionCard from "@/components/SectionCard.vue";
import { toast } from "@/utils/toast";
import { errorText } from "@/utils/api";
import {
	addPasskey,
	canUsePasskeys,
	cancelled,
	getPasskeys,
	passkeyHere,
	removePasskey,
} from "@/utils/passkey";

const rows = ref([]);
const loaded = ref(false);
const usable = ref(false);
const here = ref(passkeyHere());
const adding = ref(false);
const removing = ref("");
const confirming = ref("");
// a phone whose passkey was removed elsewhere can add one again
const hasHere = computed(() => rows.value.some((row) => row.credential_id === here.value));

const day = (value) =>
	dayjs(value).isSame(dayjs(), "day") ? "today" : dayjs(value).format("D MMM YYYY");
const usedText = (row) =>
	[`Added ${day(row.added)}`, row.last_used && `last used ${day(row.last_used)}`]
		.filter(Boolean)
		.join(" · ");

async function load() {
	try {
		rows.value = await getPasskeys();
		here.value = passkeyHere();
	} catch (e) {
		toast.error("Fingerprint logins couldn't be loaded", errorText(e));
	} finally {
		loaded.value = true;
	}
}

async function add() {
	adding.value = true;
	try {
		const row = await addPasskey();
		here.value = passkeyHere();
		rows.value = [row, ...rows.value];
		toast.success("This phone now logs you in with fingerprint or face");
	} catch (e) {
		if (!cancelled(e)) toast.error("This phone wasn't added", errorText(e));
	} finally {
		adding.value = false;
	}
}

async function remove(row) {
	if (confirming.value !== row.name) {
		confirming.value = row.name;
		return;
	}
	removing.value = row.name;
	try {
		await removePasskey(row);
		here.value = passkeyHere();
		rows.value = rows.value.filter((r) => r.name !== row.name);
		toast.success(`${row.device} no longer logs you in`);
	} catch (e) {
		toast.error(`${row.device} wasn't removed`, errorText(e));
	} finally {
		removing.value = "";
		confirming.value = "";
	}
}

defineExpose({ load });

onMounted(async () => {
	usable.value = await canUsePasskeys();
	load();
});
</script>
