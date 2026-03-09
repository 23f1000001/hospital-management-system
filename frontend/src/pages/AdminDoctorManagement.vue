<script setup>
import { computed, onMounted, ref } from "vue";

const doctors = ref([]);
const loading = ref(false);
const errorMessage = ref("");
const showUpdateModal = ref(false);
const showAddModal = ref(false);
const selectedDoctorId = ref(null);
const updateForm = ref({
  name: "",
  specialization: "",
  consult_fee: "",
  email: "",
});
const addForm = ref({
  doctor_id: null,
  name: "",
  specialization: "",
  consult_fee: "",
  email: "",
});

const nextAvailableDoctorId = computed(() => {
  if (!doctors.value.length) return 1;
  const maxId = Math.max(
    ...doctors.value.map((doc) => Number(doc.doctor_id) || 0),
  );
  return maxId + 1;
});

async function fetchDoctors() {
  loading.value = true;
  errorMessage.value = "";

  try {
    const res = await fetch("http://127.0.0.1:5000/api/admin/doctorinfo");
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to fetch doctors";
      return;
    }
    doctors.value = data;
  } catch (err) {
    errorMessage.value = "An error occurred while fetching doctors";
  } finally {
    loading.value = false;
  }
}

async function deleteDoctor(id) {
  try {
    const res = await fetch(
      "http://127.0.0.1:5000/api/admin/doctorinfo/" + id,
      {
        method: "DELETE",
      },
    );
    if (!res.ok) {
      const data = await res.json();
      errorMessage.value = data.error || data.msg || "Failed to delete doctor";
      return;
    }
  } catch (err) {
    errorMessage.value = "An error occurred while deleting doctor";
  } finally {
    fetchDoctors();
  }
}

function openUpdateModal(doc) {
  selectedDoctorId.value = doc.doctor_id;
  errorMessage.value = "";
  updateForm.value = {
    name: doc.name,
    specialization: doc.specialization,
    consult_fee: doc.consult_fee,
    email: doc.email,
  };
  showAddModal.value = false;
  showUpdateModal.value = true;
}
async function updateDoctor() {
  try {
    const res = await fetch(
      "http://127.0.0.1:5000/api/admin/doctorinfo/" + selectedDoctorId.value,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(updateForm.value),
      },
    );

    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to update doctor";
      return;
    }

    showUpdateModal.value = false;
    fetchDoctors();
  } catch (err) {
    errorMessage.value = "An error occurred while updating doctor";
  }
}

function openNewDoctorModal() {
  selectedDoctorId.value = null;
  errorMessage.value = "";
  addForm.value = {
    doctor_id: nextAvailableDoctorId.value,
    name: "",
    specialization: "",
    consult_fee: "",
    email: "",
  };
  showUpdateModal.value = false;
  showAddModal.value = true;
}

async function addDoctor() {
  try {
    const res = await fetch("http://127.0.0.1:5000/api/admin/doctorinfo/add", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(addForm.value),
    });

    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to add doctor";
      return;
    }

    showAddModal.value = false;
    fetchDoctors();
  } catch (err) {
    errorMessage.value = "An error occurred while adding doctor";
  }
}

onMounted(() => {
  fetchDoctors();
});
</script>

<template>
  <h1>Admin Doctor Management</h1>
  <p>
    Here you can manage doctor profiles, including adding new doctors, updating
    existing profiles
  </p>
  <li v-for="doc in doctors" :key="doc.doctor_id">
    #{{ doc.doctor_id }} - {{ doc.name }} - {{ doc.specialization }} -
    {{ doc.consult_fee }} - {{ doc.email }} -
    <button @click="openUpdateModal(doc)">Edit</button> -
    <button @click="deleteDoctor(doc.doctor_id)">Delete</button>
  </li>
  <div v-if="showUpdateModal">
    <h2>Update Doctor</h2>
    <form @submit.prevent="updateDoctor">
      <input v-model="updateForm.name" placeholder="Name" required />
      <input
        v-model="updateForm.specialization"
        placeholder="Specialization"
        required
      />
      <input
        v-model="updateForm.consult_fee"
        placeholder="Consult Fee"
        required
      />
      <input v-model="updateForm.email" placeholder="Email" required />
      <button type="submit">Update</button>
      <button type="button" @click="showUpdateModal = false">Cancel</button>
    </form>
  </div>
  <div>
    <button @click="fetchDoctors">Refresh List</button>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <button @click="openNewDoctorModal">Add New Doctor</button>
  </div>
  <div v-if="showAddModal">
    <h2>Add New Doctor</h2>
    <form @submit.prevent="addDoctor">
      <input v-model="addForm.doctor_id" placeholder="Doctor ID" readonly />
      <input v-model="addForm.name" placeholder="Name" required />
      <input
        v-model="addForm.specialization"
        placeholder="Specialization"
        required
      />
      <input v-model="addForm.consult_fee" placeholder="Consult Fee" required />
      <input v-model="addForm.email" placeholder="Email" required />
      <button type="submit">Add</button>
      <button type="button" @click="showAddModal = false">Cancel</button>
    </form>
  </div>
</template>
