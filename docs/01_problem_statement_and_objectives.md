# 1. Problem Statement and Project Objectives

**Project:** Doctor Consultation Booking System (CareBook)  
**USN:** 43  

## 1.1 Problem Statement

In many small-to-medium clinics and outpatient healthcare centers, consultation appointments are still scheduled manually via phone calls, walk-in registers, or paper diaries. This traditional process creates several operational bottlenecks:

- **Lack of Real-Time Visibility:** Patients cannot easily check which specialists are available on a specific date or view open time slots before visiting the clinic.
- **Double Bookings and Scheduling Conflicts:** Manual registers often lead to accidental double booking of the same doctor for the same time slot, causing long waiting times and patient dissatisfaction.
- **Poor Appointment Tracking:** Patients and receptionists struggle to track cancellations, confirmations, and doctor consultation notes reliably.
- **Administrative Overhead:** Managing doctor rosters, updating schedules, and compiling basic clinic statistics manually is time-consuming and error-prone.

There is a clear need for a simple, reliable, web-based consultation booking system that digitizes doctor discovery, slot-based appointment scheduling, schedule management, and clinic administration using lightweight open-source technologies.

## 1.2 Project Objectives

The primary objectives of the **Doctor Consultation Booking System** are:

1. **Digital Doctor Discovery:** Enable patients to browse verified doctors and filter them quickly by medical specialization or name.
2. **Conflict-Free Slot Booking:** Allow patients to select a consultation date, view real-time available vs. booked 30-minute time slots, and book appointments while strictly preventing duplicate bookings at both application and database levels.
3. **Role-Based Access Control:** Provide dedicated, password-protected portals for **Patients**, **Doctors**, and **Administrators**.
4. **Doctor Schedule & Status Control:** Empower doctors to manage their weekly consultation availability slots and update appointment statuses (`Pending`, `Confirmed`, `Completed`, `Cancelled`) with clinical notes.
5. **Centralized Clinic Administration:** Allow administrators to add, edit, and remove doctors, inspect registered patients, oversee all appointments, and monitor basic clinic statistics.
6. **Maintainable SEPM Design:** Deliver clean, modular Python Flask and SQLite code backed by comprehensive software engineering documentation and automated test verification.
