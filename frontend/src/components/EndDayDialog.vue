<template>
	<Dialog v-model="open" :options="{ title: 'End your day?', size: 'md' }" @after-leave="reset">
		<template #body-content>
			<div class="flex flex-col gap-4">
				<p class="text-base text-ink-gray-7">
					You started at {{ timeOf(attendance.since) }}. Your location and time are
					recorded when you end the day.
				</p>
				<LocationCard v-if="open" v-model="location" :optional="!boot.location_required" />
				<div class="flex flex-col gap-1.5">
					<label for="end-note" class="text-sm font-medium text-ink-gray-7">
						Note <span class="font-normal text-ink-gray-5">(optional)</span>
					</label>
					<Textarea
						id="end-note"
						v-model="note"
						:rows="2"
						size="lg"
						variant="subtle"
						maxlength="500"
						placeholder="e.g. 3 visits done, cheque collected"
					/>
				</div>
				<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
			</div>
		</template>
		<template #actions>
			<Button
				variant="solid"
				size="lg"
				class="w-full btn-lg"
				:disabled="!location && boot.location_required"
				:loading="busy"
				@click="end"
			>
				End my day
			</Button>
		</template>
	</Dialog>
</template>

<script setup>
import { Button, Dialog, Textarea } from "frappe-ui";
import { toast } from "@/utils/toast";
import { ref } from "vue";
import { useRouter } from "vue-router";
import LocationCard from "@/components/LocationCard.vue";
import { boot } from "@/boot";
import { attendance, endDay } from "@/attendance";
import { errorText } from "@/utils/api";
import { timeOf } from "@/utils/format";
import { deviceTime, newClientId } from "@/utils/location";

const open = defineModel({ type: Boolean, default: false });

const location = ref(null);
const note = ref("");
const error = ref("");
const busy = ref(false);
let clientId = newClientId();
const router = useRouter();

async function end() {
	busy.value = true;
	error.value = "";
	try {
		const state = await endDay({
			location: { ...(location.value || {}), device_time: deviceTime() },
			client_id: clientId,
			note: note.value,
		});
		open.value = false;
		toast.success(`Day ended at ${timeOf(state.ended_at)}`);
		// Sales One closes with the day: the check-in screen offers Pranera Connect or a new start
		router.replace({ name: "CheckIn" });
	} catch (e) {
		error.value = errorText(
			e,
			"Your day couldn't be ended. Check your connection and try again."
		);
	} finally {
		busy.value = false;
	}
}

function reset() {
	location.value = null;
	note.value = "";
	error.value = "";
	clientId = newClientId();
}
</script>
