<script setup>
import { ref } from "vue";
const slots = ref([
  "09:00",
  "10:00",
  "11:00",
  "14:00",
  "15:00",
  "16:00",
  "17:00",
]);
const availabilityRows = ref([]);
const loading = ref(false);
const errorMessage = ref("");
const selectedDate = ref("");

// Temporary: use current doctor profile id directly.
// Later replace with a dynamic value from authenticated user context.
const doctorId = 1;

async function fetchAvailabilityForDate() {
  if (!selectedDate.value) return;
  loading.value = true;
  errorMessage.value = "";
  try {
    const res = await fetch(
      `http://127.0.0.1:5000/api/doctor/${doctorId}/availability?date=${selectedDate.value}`,
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch availability";
      return;
    }
    availabilityRows.value = data.slots || [];
  } catch (err) {
    errorMessage.value = "An error occurred while fetching availability";
  } finally {
    loading.value = false;
  }
}

async function toggleSlotAvailability(timeSlot) {
  if (!selectedDate.value) return;
  errorMessage.value = "";

  const current = slotInfo(timeSlot);
  if (current?.is_booked) {
    errorMessage.value = "Booked slots cannot be changed";
    return;
  }

  const nextAvailability = !current?.is_available;

  try {
    const res = await fetch(
      `http://127.0.0.1:5000/api/doctor/${doctorId}/availability`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          date: selectedDate.value,
          time_slot: timeSlot,
          is_available: nextAvailability,
        }),
      },
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to update availability";
      return;
    }
    await fetchAvailabilityForDate();
  } catch (err) {
    errorMessage.value = "An error occurred while updating availability";
  }
}

function slotInfo(timeSlot) {
  return availabilityRows.value.find((s) => s.time_slot === timeSlot);
}
</script>

<template>
  <div>
    <h1>Doctor Availabilities</h1>
    <p>
      This page will allow doctor to add dates he is available or not available
      for
    </p>
  </div>

  <input
    type="date"
    v-model="selectedDate"
    @change="fetchAvailabilityForDate"
  />
  <p v-if="errorMessage">{{ errorMessage }}</p>

  <div v-for="slot in slots" :key="slot">
    <span>{{ slot }}</span>
    <button
      @click="toggleSlotAvailability(slot)"
      :disabled="slotInfo(slot)?.is_booked"
    >
      {{ slotInfo(slot)?.is_available ? "Unset" : "Set Available" }}
    </button>
    <span v-if="slotInfo(slot)?.is_booked">Booked</span>
    <span v-else-if="slotInfo(slot)?.is_available">Available</span>
    <span v-else>Not set</span>
  </div>
</template>

<style scoped></style>
