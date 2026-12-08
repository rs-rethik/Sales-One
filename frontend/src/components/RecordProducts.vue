<template>
	<ProductCatalog
		v-model="browsing"
		:lines="cart"
		@add="add"
		@qty="(code, qty) => setLine(cart, code, 'qty', qty)"
		@rate="(code, rate) => setLine(cart, code, 'rate', rate)"
		@remove="(code) => (cart = withoutCode(cart, code))"
		@scan="scanning = true"
	/>
	<BarcodeScanner v-model="scanning" @code="onCode" />
</template>

<script setup>
// The products of a lead or deal already made, changed in the lead form's catalogue over the lead's
// own page. open(): the saved cart goes into the catalogue; Done saves what changed.
import { ref, watch } from "vue";
import BarcodeScanner from "@/components/BarcodeScanner.vue";
import ProductCatalog from "@/components/ProductCatalog.vue";
import { errorText, get, post } from "@/utils/api";
import { cartLine, scannedRow, setLine, withoutCode } from "@/utils/cart";
import { toast } from "@/utils/toast";

const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
});
const emit = defineEmits(["saved"]);

const cart = ref([]);
const browsing = ref(false);
const scanning = ref(false);
const saving = ref(false);
let saved = "";

const payload = () =>
	JSON.stringify(
		cart.value.map((line) => ({
			item_code: line.item_code,
			qty: line.qty || 0,
			rate: line.rate,
		}))
	);

async function open() {
	try {
		cart.value = await get("sales_one.api.create.get_record_products", {
			doctype: props.doctype,
			name: props.name,
		});
		saved = payload();
		browsing.value = true;
	} catch (e) {
		toast.error(errorText(e, "The products couldn't be loaded. Try again."));
	}
}

function add(row) {
	if (!cart.value.some((line) => line.item_code === row.name))
		cart.value.push(cartLine(row, true));
}

async function onCode(code) {
	const row = await scannedRow(code);
	if (row) add(row);
	else toast.error(`No product with the code “${code}”. Search for it instead.`);
}

// Done (or Back) closes the catalogue: save the cart if it changed; a problem opens it again
watch(browsing, async (isOpen) => {
	if (isOpen || saving.value) return;
	const items = payload();
	if (items === saved) return;
	const missing = cart.value.find((line) => line.rate == null);
	if (missing) {
		toast.error(`Type the rate for ${missing.item_name}.`);
		browsing.value = true;
		return;
	}
	saving.value = true;
	try {
		await post("sales_one.api.create.set_record_products", {
			doctype: props.doctype,
			name: props.name,
			items: JSON.parse(items),
		});
		saved = items;
		toast.success("Products saved");
		emit("saved");
	} catch (e) {
		toast.error(errorText(e, "The products couldn't be saved. Try again."));
		browsing.value = true;
	} finally {
		saving.value = false;
	}
});

defineExpose({ open });
</script>
