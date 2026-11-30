<template>
	<PageBody title="Visits" subtitle="Customer visits you check in to from the field." hero>
		<template #actions>
			<Button
				variant="solid"
				class="tap shrink-0"
				@click="router.push({ name: 'VisitCheckIn' })"
			>
				<template #prefix><LucideMapPin class="size-4" /></template>
				Check in
			</Button>
		</template>
		<section class="panel flex flex-col items-start gap-3 p-5">
			<span
				class="grid size-10 place-items-center rounded-field bg-surface-green-2 text-ink-green-7"
			>
				<LucideMapPinned class="size-5" />
			</span>
			<div class="flex flex-col gap-1">
				<h2 class="text-lg font-semibold text-ink-gray-9">No visits yet</h2>
				<p class="text-base text-ink-gray-6">
					When you check in at a customer, the visit shows here with its purpose, notes
					and what to do next. Planned visits for the day will show here too.
				</p>
			</div>
			<NextStepNote
				>Visit check-in isn't switched on yet. Until then, record a visit with
				Capture.</NextStepNote
			>
		</section>
	</PageBody>
</template>

<script setup>
import { Button } from "frappe-ui";
import { useRouter } from "vue-router";
import NextStepNote from "@/components/NextStepNote.vue";
import PageBody from "@/components/PageBody.vue";

const router = useRouter();
</script>
