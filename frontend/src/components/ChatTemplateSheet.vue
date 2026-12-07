<template>
	<BottomSheet
		v-model="open"
		title="Send a template"
		subtitle="The 24-hour window is closed. WhatsApp takes only an approved template now."
	>
		<div class="flex flex-col gap-3 px-5 pb-5">
			<p v-if="loading" class="text-base text-ink-gray-6">Loading templates…</p>
			<p v-else-if="loadError" class="text-base text-ink-red-6">{{ loadError }}</p>
			<p v-else-if="!templates.length" class="text-base text-ink-gray-6">
				There are no approved templates yet. Ask your manager to add one in Pranera
				Connect.
			</p>
			<template v-else>
				<FormField v-slot="{ id }" label="Template">
					<SelectField
						:id="id"
						v-model="picked"
						label="Template"
						:options="templates.map((t) => ({ label: t.label, value: t.name }))"
					/>
				</FormField>
				<template v-if="template">
					<p
						class="whitespace-pre-wrap rounded-field bg-surface-gray-2 px-3 py-2 text-sm text-ink-gray-8"
					>
						{{ preview }}
					</p>
					<FormField
						v-for="n in template.params"
						:key="n"
						v-slot="{ id }"
						:label="`Value ${n}`"
					>
						<input
							:id="id"
							v-model="values[n - 1]"
							type="text"
							class="field"
							required
						/>
					</FormField>
				</template>
				<p v-if="error" class="text-sm text-ink-red-6" role="alert">{{ error }}</p>
				<Button
					variant="solid"
					size="lg"
					:loading="sending"
					:disabled="!ready"
					@click="send"
				>
					Send template
				</Button>
			</template>
		</div>
	</BottomSheet>
</template>

<script setup>
// The approved templates a Meta WhatsApp chat may get after its 24-hour window has closed.
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import FormField from "@/components/FormField.vue";
import SelectField from "@/components/SelectField.vue";
import { errorText, get, post } from "@/utils/api";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({ chat: { type: String, required: true } });
const emit = defineEmits(["sent"]);

const templates = ref([]);
const loading = ref(false);
const loadError = ref("");
const picked = ref("");
const values = ref([]);
const sending = ref(false);
const error = ref("");

const template = computed(() => templates.value.find((t) => t.name === picked.value));
const preview = computed(() =>
	(template.value?.body || "").replace(
		/\{\{(\d+)\}\}/g,
		(all, n) => values.value[n - 1]?.trim() || all
	)
);
const ready = computed(
	() =>
		template.value &&
		Array.from({ length: template.value.params }, (_, i) => values.value[i]?.trim()).every(
			Boolean
		)
);

watch(open, async (isOpen) => {
	if (!isOpen || templates.value.length) return;
	loading.value = true;
	loadError.value = "";
	try {
		templates.value = await get("periskope_connector.api.compose.meta_templates", {
			chat: props.chat,
		});
	} catch (e) {
		loadError.value = errorText(e, "Templates couldn't be loaded. Try again.");
	} finally {
		loading.value = false;
	}
});
watch(picked, () => (values.value = []));

async function send() {
	sending.value = true;
	error.value = "";
	try {
		const message = await post("periskope_connector.api.compose.send_template", {
			chat: props.chat,
			template: picked.value,
			params: values.value.slice(0, template.value.params),
		});
		emit("sent", message);
		open.value = false;
		picked.value = "";
	} catch (e) {
		error.value = errorText(e, "The template wasn't sent. Try again.");
	} finally {
		sending.value = false;
	}
}
</script>
