# System Architecture & Requirements Specification

## 1. System Overview & Tech Stack
* **Mobile Application:** Flutter
* **Web Application:** Next.js
* **Backend API:** FastAPI

---

## 2. Responsibilities Allocation

### Wilson (Backend, AI & Data Engineering)
* **AI Engine:** NLP (API AI) & Computer Vision (Comvis)
* **Data Aggregation:** Scraping Agriculture Data
* **Mobile Integration:** Mobile API Development
* **Geospatial Systems:** OpenStreetMap integration engine

### REI (Frontend, Database & Business Logic)
* **Web Frontend:** UI Website (Public & Admin panels)
* **Web Integration:** Admin UI + API integration
* **Persistence Layer:** DATABASE SYSTEM design and management
* **Web Backend:** Logic API Website

---

## 3. Component Breakdown

### A. Mobile Application (Target: Koperasi Members / Farmers)
* **User Persona:** Low literacy, low/poor connectivity zones, requires highly visual and accelerated workflows.
* **Functional Flow & User Experience:**
    1.  **Voice Input Initialization:** Farmer opens the application.
    2.  **Single-Action Interface:** Screen displays exactly **1 major button** ("Lapor Setoran" / Report Deposit).
    3.  **Audio Stream Processing:** Farmer holds/presses the button and speaks natively (e.g., *"Setoran 200 Telur"* / Deposit 200 Eggs). System provides option to repeat audio.
        * *Backend Pipeline:* **NLP to JSON** parsing engine.
    4.  **Computer Vision Verification:** The camera interface activates automatically. Screen displays explicit, simplified visual instructions.
        * *Action:* User captures a photo of the physical asset stack (e.g., stack of eggs).
        * *Backend Pipeline:* Computer Vision evaluation to confirm validation status (True/False verification matching the audio declaration).
    5.  **Submission Confirmation:** User hits "Kirim Koperasi" (Send to Koperasi). The screen renders a full-page green checkmark indicating asynchronous processing/success.

### B. Web Application
#### Public Portal
* **Target:** National Buyers (Pembeli Nasional)
* **Key Features:**
    * **Verified Product Visualization:** Showcases authenticated village products.
    * **Geospatial Integration:** Embedded OpenStreetMap layer for geographic distribution.
    * **Market Analytics:** Supply & Demand Heatmap detailing regional production vs. market deficits with granular drill-down views.

#### Admin Portal
* **Target:** Koperasi Administrators (Admin Koperasi)
* **Key Features:**
    * **Verification Dashboard:** Interface to review, audit, and approve data submissions received from mobile cooperative members.

---

## 4. Supplementary Core Modules
* **Supply & Demand Analytic Engine:** A specialized module tracking market supply/demand flows fed by regional public complaints and community submissions ("System Supply demand dari keluhan masyarakat").
