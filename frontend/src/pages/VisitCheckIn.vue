<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			:title="customer ? `Visit ${customer.title}` : 'Visit check-in'"
			back="Back"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<div class="form-page">
				<div class="form-columns form-even">
					<div>
						<FormCard title="Where">
							<FormField v-slot="{ id }" label="Customer">
								<CustomerPicker
									:id="id"
									v-model="customer"
									placeholder="Who are you visiting?"
								/>
							</FormField>

							<LocationCard v-model="location" :optional="true" />
							<p class="-mt-2 text-sm text-ink-gray-5">
								The distance to the customer's address, and how close you must be,
								come with the visit rules.
							</p>
						</FormCard>
					</div>
					<div>
						<FormCard title="The visit">
							<FormField label="Purpose">
								<ChoicePills
									v-model="purpose"
									:options="['Follow-up', 'Sample', 'Collection', 'Complaint']"
								/>
							</FormField>
							<FormField v-slot="{ id }" label="What happened">
								<textarea
									:id="id"
									v-model="notes"
									rows="3"
									class="field"
									placeholder="Type, or hold the mic on your keyboard to speak"
								/>
							</FormField>
							<FormField label="Shop, sample or cheque">
								<div
									class="grid h-20 place-items-center rounded-field border border-dashed border-outline-gray-3 text-ink-gray-5"
								>
									<LucideCamera class="size-6" />
								</div>
							</FormField>
							<div class="grid grid-cols-[1fr_auto] gap-2">
								<FormField v-slot="{ id }" label="Next step">
									<input
										:id="id"
										v-model="nextStep"
										type="text"
										class="field"
										placeholder="Send quote"
									/>
								</FormField>
								<FormField v-slot="{ id }" label="When">
									<DateField
										:id="id"
										v-model="nextDate"
										:min="today"
										label="When"
									/>
								</FormField>
							</div>
						</FormCard>
					</div>
				</div>
			</div>
		</PageBody>
		<FormFooter
			label="Check in"
			wide
			note="Visit check-in isn't switched on yet, so this can't be saved. Use Capture for now."
		/>
	</div>
</template>

<script setup>
import dayjs from "dayjs";
import { ref } from "vue";
import { useRoute } from "vue-router";
import DateField from "@/components/DateField.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import CustomerPicker from "@/components/CustomerPicker.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import LocationCard from "@/components/LocationCard.vue";
import PageBody from "@/components/PageBody.vue";
import { isRoomy } from "@/desktop";
import { contextFrom } from "@/utils/context";

const route = useRoute();
const customer = ref(contextFrom(route));
const location = ref(null);
const purpose = ref("");
const notes = ref("");
const nextStep = ref("");
const today = dayjs().format("YYYY-MM-DD");
const nextDate = ref(dayjs().add(2, "day").format("YYYY-MM-DD"));
</script>
