# 3. System Diagrams

All architecture and behavioral models below are written in Mermaid syntax.

## 3.1 Use Case Diagram

```mermaid
flowchart LR
    Patient(["Patient"])
    Doctor(["Doctor"])
    Admin(["Administrator"])

    subgraph System["CareBook Doctor Consultation Booking System"]
        UC1(["Register Account"])
        UC2(["Login / Logout"])
        UC3(["Browse & Filter Doctors"])
        UC4(["Check Date & Slot Availability"])
        UC5(["Book Appointment"])
        UC6(["View & Cancel Appointments"])
        UC7(["View Scheduled Appointments"])
        UC8(["Update Appointment Status & Notes"])
        UC9(["Manage Weekly Availability"])
        UC10(["Add / Edit / Remove Doctors"])
        UC11(["View Registered Patients"])
        UC12(["Manage All Appointments"])
        UC13(["View Dashboard Statistics"])
    end

    Patient --> UC1
    Patient --> UC2
    Patient --> UC3
    Patient --> UC4
    Patient --> UC5
    Patient --> UC6

    Doctor --> UC2
    Doctor --> UC7
    Doctor --> UC8
    Doctor --> UC9

    Admin --> UC2
    Admin --> UC10
    Admin --> UC11
    Admin --> UC12
    Admin --> UC13
```

---

## 3.2 Activity Diagram (Appointment Booking Workflow)

```mermaid
flowchart TD
    Start(["Start"]) --> Browse["Patient Browses / Filters Doctors"]
    Browse --> SelectDoc["Select Doctor & Click Book Appointment"]
    SelectDoc --> AuthCheck{"Is Patient Logged In?"}
    AuthCheck -- "No" --> LoginPage["Redirect to Login / Registration"]
    LoginPage --> AuthCheck
    AuthCheck -- "Yes" --> PickDate["Select Appointment Date"]
    PickDate --> FetchSlots["Fetch Doctor Slots for Day of Week"]
    FetchSlots --> SlotsExist{"Available Slots Exist?"}
    SlotsExist -- "No" --> PickDate
    SlotsExist -- "Yes" --> SelectSlot["Select Open Time Slot & Enter Reason"]
    SelectSlot --> SubmitForm["Submit Booking Form"]
    SubmitForm --> ServerValidate{"Valid Date, Slot & No Existing Active Booking?"}
    ServerValidate -- "No" --> ShowError["Display Validation / Conflict Error"]
    ShowError --> PickDate
    ServerValidate -- "Yes" --> SaveDB["Insert Appointment (Status = Pending)"]
    SaveDB --> ConfirmUI["Redirect to My Appointments with Success Message"]
    ConfirmUI --> End(["End"])
```

---

## 3.3 Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS {
        INTEGER id PK
        TEXT full_name
        TEXT email UK
        TEXT phone
        TEXT password_hash
        TEXT role "patient | doctor | admin"
        TIMESTAMP created_at
    }

    DOCTORS {
        INTEGER id PK
        INTEGER user_id FK, UK
        TEXT specialization
        TEXT qualification
        INTEGER experience_years
        INTEGER consultation_fee
        TEXT bio
        INTEGER is_active
    }

    AVAILABILITY {
        INTEGER id PK
        INTEGER doctor_id FK
        TEXT day_of_week
        TEXT start_time
        TEXT end_time
        INTEGER is_available
    }

    APPOINTMENTS {
        INTEGER id PK
        INTEGER patient_id FK
        INTEGER doctor_id FK
        INTEGER availability_id FK
        TEXT appointment_date
        TEXT time_slot
        TEXT reason
        TEXT status "Pending | Confirmed | Completed | Cancelled"
        TEXT doctor_notes
        TIMESTAMP created_at
    }

    USERS ||--o| DOCTORS : "has profile (when role=doctor)"
    USERS ||--o{ APPOINTMENTS : "books (as patient)"
    DOCTORS ||--o{ AVAILABILITY : "defines weekly slots"
    DOCTORS ||--o{ APPOINTMENTS : "receives bookings"
    AVAILABILITY ||--o{ APPOINTMENTS : "referenced by (nullable)"
```
