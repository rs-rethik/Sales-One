<template>
	<section role="status" class="flex flex-col gap-3 rounded-card bg-surface-amber-1 p-4">
		<p class="text-base text-ink-gray-9">
			<template v-if="found.kind === 'contact'">
				This number belongs to {{ who }} <strong>{{ found.organization }}</strong
				>. Make a deal for {{ found.organization }} instead of a new lead.
			</template>
			<!-- a record outside my scope: that it exists and who has it, nothing more -->
			<template v-else-if="found.restricted">
				This number is already with
				<strong>{{ found.owner_name || "another Sales Person" }}</strong
				>, as a {{ found.kind }}.
				<template v-if="newLeadAllowed">You can still save a new lead.</template>
				<template v-else>Ask them or your manager before making a new one.</template>
			</template>
			<template v-else>
				This number is already on the {{ found.kind }}
				<strong>{{ found.title }}</strong>
				<template v-if="found.owner_name"> ({{ found.owner_name }}'s)</template>.
				<template v-if="newLeadAllowed">
					Open it, or save a new lead for the same number.
				</template>
				<template v-else>Open it instead of making a new one.</template>
			</template>
		</p>
		<div v-if="!found.restricted" class="flex flex-wrap gap-2">
			<Button v-if="found.kind === 'contact'" variant="solid" @click="emit('deal')">
				New deal for {{ found.organization }}
			</Button>
			<Button
				v-else
				:variant="newLeadAllowed ? 'subtle' : 'solid'"
				@click="
					router.push({
						name: found.kind === 'deal' ? 'Deal' : 'Lead',
						params: { name: found.name },
					})
				"
			>
				Open the {{ found.kind }}
			</Button>
		</div>
	</section>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed } from "vue";
import { useRouter } from "vue-router";

// What the server found for a mobile number instead of creating a new record (create.py _existing).
const props = defineProps({
	found: { type: Object, required: true },
	// the lead form: an open lead with the number doesn't stop a new lead
	newLeadAllowed: { type: Boolean, default: false },
});
const emit = defineEmits(["deal"]);
const router = useRouter();
// "Murugan S of" when the contact has its own name, else "a contact of"
const who = computed(() =>
	props.found.title && props.found.title !== props.found.organization
		? `${props.found.title} of`
		: "a contact of"
);
</script>
