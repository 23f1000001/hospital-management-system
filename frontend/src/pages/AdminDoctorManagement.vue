<script setup>
import { computed, onMounted, ref } from "vue";

const doctors = ref([]);
const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");
const showUpdateModal = ref(false);
const showAddModal = ref(false);
const selectedDoctorId = ref(null);
const updateForm = ref({
  name: "",
  specialization: "",
  consult_fee: "",
  email: "",
  profile: "",
  description: "",
});
const addForm = ref({
  doctor_id: null,
  name: "",
  specialization: "",
  consult_fee: "",
  email: "",
  profile: "",
  description: "",
});

function isBlank(value) {
  return !String(value || "").trim();
}

function emailError(value) {
  const v = String(value || "").trim();
  if (!v) return "Email is required.";
  return v.includes("@") ? "" : "Enter a valid email address.";
}

function feeError(value) {
  const raw = String(value || "").trim();
  if (!raw) return "Consult fee is required.";
  const num = Number(raw);
  if (Number.isNaN(num)) return "Consult fee must be a number.";
  if (num < 0) return "Consult fee cannot be negative.";
  return "";
}

function nameError(value) {
  return isBlank(value) ? "Name is required." : "";
}

function specializationError(value) {
  return isBlank(value) ? "Specialization is required." : "";
}

function formHasErrors(form) {
  return !!(
    nameError(form.name) ||
    specializationError(form.specialization) ||
    emailError(form.email) ||
    feeError(form.consult_fee)
  );
}

function normalizeDoctorPayload(form) {
  return {
    ...form,
    name: String(form.name || "").trim(),
    specialization: String(form.specialization || "").trim(),
    email: String(form.email || "").trim().toLowerCase(),
    consult_fee: String(form.consult_fee || "").trim(),
    profile: String(form.profile || "").trim(),
    description: String(form.description || "").trim(),
  };
}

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
    profile: doc.profile || "",
    description: doc.description || "",
  };
  showAddModal.value = false;
  showUpdateModal.value = true;
}
async function updateDoctor() {
  try {
    const payload = normalizeDoctorPayload(updateForm.value);
    const res = await fetch(
      "http://127.0.0.1:5000/api/admin/doctorinfo/" + selectedDoctorId.value,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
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
    profile: "",
    description: "",
  };
  showUpdateModal.value = false;
  showAddModal.value = true;
}

async function addDoctor() {
  try {
    const payload = normalizeDoctorPayload(addForm.value);
    const res = await fetch("http://127.0.0.1:5000/api/admin/doctorinfo/add", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to add doctor";
      return;
    }

    showAddModal.value = false;
    successMessage.value = `Doctor added. Temporary password (shown once): ${data.temporary_password}`;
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
  <section class="hms-page">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <div>
        <h1 class="h5 mb-1">Admin Doctor Management</h1>
        <p class="text-muted mb-0">Create, update, and remove doctor profiles.</p>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-secondary btn-sm" @click="fetchDoctors">Refresh</button>
        <button class="btn btn-primary btn-sm" @click="openNewDoctorModal">Add Doctor</button>
      </div>
    </div>

    <p v-if="errorMessage" class="text-danger small">{{ errorMessage }}</p>
    <p v-if="successMessage" class="text-success small">{{ successMessage }}</p>

    <div class="card mb-3">
      <div class="card-body">
        <div class="table-responsive">
          <table class="table table-sm">
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Specialization</th>
                <th>Fee</th>
                <th>Email</th>
                <th>Profile</th>
                <th>Description</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="doc in doctors" :key="doc.doctor_id">
                <td>{{ doc.doctor_id }}</td>
                <td>{{ doc.name }}</td>
                <td>{{ doc.specialization }}</td>
                <td>{{ doc.consult_fee }}</td>
                <td>{{ doc.email }}</td>
                <td class="small">{{ doc.profile || "-" }}</td>
                <td class="small">{{ doc.description || "-" }}</td>
                <td class="d-flex gap-2">
                  <button class="btn btn-outline-primary btn-sm" @click="openUpdateModal(doc)">Edit</button>
                  <button class="btn btn-outline-danger btn-sm" @click="deleteDoctor(doc.doctor_id)">Delete</button>
                </td>
              </tr>
              <tr v-if="!doctors.length && !loading">
                <td colspan="8" class="text-muted">No doctors found.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div v-if="showUpdateModal" class="card mb-3">
      <div class="card-body">
        <h2 class="h6">Update Doctor</h2>
        <form @submit.prevent="updateDoctor" class="row g-2">
          <div class="col-12 col-md-6">
            <input v-model="updateForm.name" class="form-control" placeholder="Name" required />
            <div v-if="nameError(updateForm.name)" class="text-danger small mt-1">{{ nameError(updateForm.name) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="updateForm.specialization" class="form-control" placeholder="Specialization" required />
            <div v-if="specializationError(updateForm.specialization)" class="text-danger small mt-1">{{ specializationError(updateForm.specialization) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="updateForm.consult_fee" class="form-control" placeholder="Consult Fee" required />
            <div v-if="feeError(updateForm.consult_fee)" class="text-danger small mt-1">{{ feeError(updateForm.consult_fee) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="updateForm.email" class="form-control" placeholder="Email" required />
            <div v-if="emailError(updateForm.email)" class="text-danger small mt-1">{{ emailError(updateForm.email) }}</div>
          </div>
          <div class="col-12">
            <textarea v-model="updateForm.profile" class="form-control" rows="2" placeholder="Profile"></textarea>
          </div>
          <div class="col-12">
            <textarea v-model="updateForm.description" class="form-control" rows="3" placeholder="Description"></textarea>
          </div>
          <div class="col-12 d-flex gap-2">
            <button type="submit" class="btn btn-primary btn-sm" :disabled="formHasErrors(updateForm)">Update</button>
            <button type="button" class="btn btn-secondary btn-sm" @click="showUpdateModal = false">Cancel</button>
          </div>
        </form>
      </div>
    </div>

    <div v-if="showAddModal" class="card">
      <div class="card-body">
        <h2 class="h6">Add New Doctor</h2>
        <form @submit.prevent="addDoctor" class="row g-2">
          <div class="col-12 col-md-6">
            <input v-model="addForm.doctor_id" class="form-control" placeholder="Doctor ID" readonly />
          </div>
          <div class="col-12 col-md-6">
            <input v-model="addForm.name" class="form-control" placeholder="Name" required />
            <div v-if="nameError(addForm.name)" class="text-danger small mt-1">{{ nameError(addForm.name) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="addForm.specialization" class="form-control" placeholder="Specialization" required />
            <div v-if="specializationError(addForm.specialization)" class="text-danger small mt-1">{{ specializationError(addForm.specialization) }}</div>
          </div>
          <div class="col-12 col-md-6">
            <input v-model="addForm.consult_fee" class="form-control" placeholder="Consult Fee" required />
            <div v-if="feeError(addForm.consult_fee)" class="text-danger small mt-1">{{ feeError(addForm.consult_fee) }}</div>
          </div>
          <div class="col-12">
            <input v-model="addForm.email" class="form-control" placeholder="Email" required />
            <div v-if="emailError(addForm.email)" class="text-danger small mt-1">{{ emailError(addForm.email) }}</div>
          </div>
          <div class="col-12">
            <textarea v-model="addForm.profile" class="form-control" rows="2" placeholder="Profile"></textarea>
          </div>
          <div class="col-12">
            <textarea v-model="addForm.description" class="form-control" rows="3" placeholder="Description"></textarea>
          </div>
          <div class="col-12 d-flex gap-2">
            <button type="submit" class="btn btn-primary btn-sm" :disabled="formHasErrors(addForm)">Add</button>
            <button type="button" class="btn btn-secondary btn-sm" @click="showAddModal = false">Cancel</button>
          </div>
        </form>
      </div>
    </div>
  </section>
</template>
