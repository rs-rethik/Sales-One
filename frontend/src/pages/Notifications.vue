<template>
	<PageBody title="Notifications" :subtitle="subtitle" width="sm" hero>
		<template #actions>
			<router-link
				:to="{ name: 'NotificationSettings' }"
				class="tap grid size-10 place-items-center rounded-field text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3"
				aria-label="Notification settings"
				title="Notification settings"
			>
				<LucideSettings class="size-5" />
			</router-link>
		</template>

		<SkeletonRows v-if="loading && !rows.length" :rows="4" />
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load()">Try again</Button>
		</div>

		<div
			v-else-if="!rows.length"
			class="flex flex-col items-center gap-2 px-6 py-14 text-center"
		>
			<LucideBell class="size-8 text-ink-gray-4" />
			<p class="text-lg font-semibold text-ink-gray-9">Nothing new</p>
			<p class="max-w-xs text-base text-ink-gray-6">
				A lead or deal given to you, new messages from your customers and stock you waited
				on show here.
			</p>
			<p v-if="notes.device !== 'on'" class="pt-2">
				<router-link
					:to="{ name: 'NotificationSettings' }"
					class="text-base font-medium text-ink-blue-link"
					>Get them on your phone too</router-link
				>
			</p>
		</div>

		<template v-else>
			<Button v-if="notes.unread" class="self-end" variant="ghost" @click="readAll">
				Mark all as read
			</Button>
			<section class="panel flex flex-col">
				<button
					v-for="row in rows"
					:key="row.name"
					type="button"
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-3 text-left first:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
					@click="open(row)"
				>
					<InitialsAvatar :name="row.customer" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span
							class="truncate text-base text-ink-gray-9"
							:class="!row.is_read && 'font-semibold'"
							>{{ row.customer }}</span
						>
						<span class="truncate text-sm text-ink-gray-6"
							>{{ line(row) }} · {{ dayjs(row.modified).fromNow() }}</span
						>
					</span>
					<!-- the lane stays when the row is read, so the names line up -->
					<span class="grid size-4 shrink-0 place-items-center">
						<span v-if="!row.is_read" class="size-2 rounded-full bg-brand">
							<span class="sr-only">Unread</span>
						</span>
					</span>
				</button>
			</section>
			<Button v-if="more" class="self-center" :loading="loading" @click="load(rows.length)">
				Show older
			</Button>
		</template>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import relativeTime from "dayjs/plugin/relativeTime";
import { computed, ref, watch } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import { markRead, notes, openNotification } from "@/notifications";
import { errorText, get } from "@/utils/api";

dayjs.extend(relativeTime);

const rows = ref([]);
const more = ref(false);
const loading = ref(false);
const error = ref("");

const subtitle = computed(() => (notes.unread ? `${notes.unread} unread` : "You're up to date"));
const line = (row) => (row.times > 1 ? `${row.times} new messages` : row.title);

async function load(start = 0) {
	loading.value = true;
	error.value = "";
	try {
		const found = await get("sales_one.api.notifications.get_notifications", { start });
		rows.value = start ? [...rows.value, ...found.rows] : found.rows;
		more.value = found.more;
		notes.unread = found.unread;
	} catch (e) {
		error.value = errorText(e, "Your notifications couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
}

function open(row) {
	row.is_read = 1;
	openNotification(row);
}

async function readAll() {
	rows.value.forEach((row) => (row.is_read = 1));
	await markRead();
}

load();
// something arrived while this page is open
watch(
	() => notes.unread,
	(now, before) => now > before && load()
);
</script>
