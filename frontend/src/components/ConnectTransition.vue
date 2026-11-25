<template>
	<Teleport to="body">
		<Transition name="connect">
			<div
				v-if="ui.connecting"
				class="connect-overlay fixed inset-0 z-[60] grid place-items-center"
				:style="{ '--x': `${ui.connecting.x}px`, '--y': `${ui.connecting.y}px` }"
				role="status"
				aria-live="polite"
			>
				<div class="connect-mark flex flex-col items-center gap-4">
					<img :src="CONNECT_ICON" alt="" class="size-20 rounded-[22px] shadow-xl" />
					<p class="text-base font-medium text-[#eaf7f3]">Opening Pranera Connect</p>
					<span class="connect-dots flex gap-1.5" aria-hidden="true">
						<span /><span /><span />
					</span>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup>
import { ui } from "@/ui";

// served by Pranera Connect at run time, not part of this build
const CONNECT_ICON = "/assets/periskope_connector/pwa/icon-192.png";
</script>

<style scoped>
/* A teal circle grows from the tapped tab to fill the screen, then Pranera Connect's icon rises in. */
.connect-overlay {
	background: radial-gradient(circle at var(--x) var(--y), #13786d 0%, #0b4d47 70%);
	clip-path: circle(150% at var(--x) var(--y));
	animation: connect-grow 0.55s cubic-bezier(0.3, 0.7, 0.2, 1) both;
}
.connect-mark {
	animation: connect-rise 0.45s 0.2s cubic-bezier(0.2, 0.9, 0.3, 1.2) both;
}
.connect-dots span {
	width: 6px;
	height: 6px;
	border-radius: 9999px;
	background: #bfe9de;
	animation: connect-dot 0.9s infinite ease-in-out;
}
.connect-dots span:nth-child(2) {
	animation-delay: 0.15s;
}
.connect-dots span:nth-child(3) {
	animation-delay: 0.3s;
}
@keyframes connect-grow {
	from {
		clip-path: circle(0 at var(--x) var(--y));
	}
	to {
		clip-path: circle(150% at var(--x) var(--y));
	}
}
@keyframes connect-rise {
	from {
		opacity: 0;
		transform: translateY(16px) scale(0.85);
	}
	to {
		opacity: 1;
		transform: none;
	}
}
@keyframes connect-dot {
	0%,
	80%,
	100% {
		opacity: 0.35;
		transform: scale(0.8);
	}
	40% {
		opacity: 1;
		transform: scale(1);
	}
}
.connect-leave-active {
	transition: opacity 0.2s ease;
}
.connect-leave-to {
	opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
	.connect-overlay,
	.connect-mark,
	.connect-dots span {
		animation: none;
	}
}
</style>
