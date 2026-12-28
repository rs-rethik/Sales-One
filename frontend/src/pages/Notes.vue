<template>
	<PageBody
		title="My notes"
		subtitle="What you typed or recorded"
		back="Back"
		:create="canCreate ? { to: { name: 'NewNote' }, label: 'New note' } : null"
	>
		<PillTabs v-model="tab" :tabs="TABS" />
		<div v-if="loading && !data" class="flex flex-col gap-3" aria-busy="true">
			<div class="h-24 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-24 animate-pulse rounded-card bg-surface-gray-2" />
		</div>
		<div v-else-if="error && !data" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>
		<template v-else-if="data">
			<p v-if="!data.rows.length" class="panel px-4 py-4 text-base text-ink-gray-6">
				{{ tab === "unfiled" ? "Every note is linked." : "No notes yet." }}
			</p>
			<section v-else class="panel flex flex-col">
				<NoteCard v-for="note in data.rows" :key="note.name" :note="note">
					<router-link
						v-if="note.record"
						:to="recordRoute(note.record)"
						class="tap min-w-0 max-w-full truncate font-medium text-brand-ink"
					>
						{{ recordKind(note.record.doctype) }}: {{ note.record.title }}
					</router-link>
					<button
						v-else
						type="button"
						class="tap flex items-center gap-1 rounded-control bg-brand-soft px-3 py-1 font-medium text-brand-ink active:opacity-80"
						@click="openLink(note)"
					>
						<LucideLink class="size-4" /> Link
					</button>
				</NoteCard>
			</section>
			<Button v-if="data.more" class="self-center" :loading="loadingMore" @click="more">
				Show more
			</Button>
		</template>

		<BottomSheet v-model="linking" title="Link this note">
			<div class="flex min-h-64 flex-col gap-3 px-5 pb-5 pt-2">
				<RecordPicker v-model="target" customers />
				<p v-if="linkError" role="alert" class="text-sm text-ink-red-7">{{ linkError }}</p>
				<Button
					variant="solid"
					size="lg"
					class="w-full"
					:disabled="!target"
					:loading="saving"
					@click="link"
				>
					Link note
				</Button>
			</div>
		</BottomSheet>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import { ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import NoteCard from "@/components/NoteCard.vue";
import PageBody from "@/components/PageBody.vue";
import PillTabs from "@/components/PillTabs.vue";
import RecordPicker from "@/components/RecordPicker.vue";
import { boot } from "@/boot";
import { errorText, get, post } from "@/utils/api";
import { dropKept, useKept } from "@/utils/kept";
import { recordKind, recordRoute } from "@/utils/notes";
import { toast } from "@/utils/toast";

const TABS = [
	{ value: "all", label: "All" },
	{ value: "unfiled", label: "Not linked" },
];
const canCreate = boot.can_create?.["FCRM Note"] !== false;
const tab = ref("all");
const read = (start = 0) =>
	get("sales_one.api.notes.my_notes", { start, unfiled: tab.value === "unfiled" ? 1 : 0 });
const { data, loading, error, load, show } = useKept(
	() => `notes:${tab.value}`,
	() => read(),
	"Your notes couldn't be loaded. Check your connection and try again."
);
watch(tab, () => {
	show();
	load();
});

const loadingMore = ref(false);
async function more() {
	const shown = data.value;
	loadingMore.value = true;
	try {
		const next = await read(shown.rows.length);
		// another tab was picked, or the list read again, meanwhile
		if (data.value !== shown) return;
		const have = new Set(shown.rows.map((note) => note.name));
		shown.rows.push(...next.rows.filter((note) => !have.has(note.name)));
		shown.more = next.more;
	} catch (e) {
		toast.error(errorText(e, "More notes couldn't be loaded. Try again."));
	} finally {
		loadingMore.value = false;
	}
}

const linking = ref(false);
const noteToLink = ref(null);
const target = ref(null);
const saving = ref(false);
const linkError = ref("");
function openLink(note) {
	noteToLink.value = note;
	target.value = null;
	linkError.value = "";
	linking.value = true;
}

async function link() {
	const record = target.value;
	saving.value = true;
	linkError.value = "";
	try {
		await post("sales_one.api.notes.file_note", {
			note: noteToLink.value.name,
			reference_doctype: record.doctype,
			reference_docname: record.name,
		});
		linking.value = false;
		dropKept("notes:");
		dropKept(
			record.doctype === "Customer"
				? `customer:${record.name}`
				: `${record.doctype}:${record.name}`
		);
		toast.success(`Linked to ${record.title}`);
		load();
	} catch (e) {
		linkError.value = errorText(e, "The note couldn't be linked. Try again.");
	} finally {
		saving.value = false;
	}
}

load();
</script>
