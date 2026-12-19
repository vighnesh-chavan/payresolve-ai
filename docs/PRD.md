# PayResolve AI
## Product Requirements Document

| Attribute | Details |
|---|---|
| Version | 2.0 — MVP |
| Event | Gemini 4 Idea Sprints, Pune |
| Date | 19 December 2026 |
| Theme | Finance |
| Development window | 8 hours |
| Product type | Agentic AI application |
| Architecture | Multi-agent orchestration with human-in-the-loop |
| Target audience | Merchants and payment operations teams |
| Development environment | Google Antigravity |
| Deployment | Google Cloud Run |
| Developer | Vighnesh Chavan |

---

# 1. Executive summary

PayResolve AI is an autonomous payment investigation and resolution platform that investigates financial discrepancies using multimodal AI, multi-agent orchestration, external APIs and retrieval-augmented generation.

The platform accepts customer complaints, payment screenshots and receipts, autonomously gathers evidence from multiple systems, identifies potential root causes and recommends corrective actions.

Financially sensitive actions require explicit human approval before execution.

The application maintains an auditable record of every investigation, tool invocation, recommendation and resolution.

### Product tagline

**Stop telling customers to wait 5–7 days. Find out what happened.**

### Value proposition

Transform fragmented payment investigations into automated, evidence-backed and explainable resolution workflows.

---

# 2. Problem statement

Consider a customer who pays ₹4,999 for an order. The money is debited from their account, but the merchant's application displays a failed order.

The customer contacts support.

A support engineer must manually investigate multiple systems.

- Customer complaints
- Payment screenshots and receipts
- Payment gateway records
- Internal order management systems
- Webhook delivery logs
- Application processing logs
- Refund history
- Merchant resolution policies

Each system contains only part of the information required to understand the incident.

### Current challenges

| Challenge | Business impact |
|---|---|
| Fragmented transaction information | Longer investigation time |
| Manual reconciliation | Increased operational costs |
| Generic support responses | Poor customer experience |
| Incorrect diagnosis | Unnecessary refunds |
| Duplicate resolution attempts | Financial losses |
| Missing audit records | Reduced accountability |
| Inconsistent policy interpretation | Operational risk |

### Existing investigation workflow

```mermaid
flowchart TD
    A[Customer complaint] --> B[Support executive]
    B --> C[Check payment gateway]
    C --> D[Check merchant database]
    D --> E[Check webhook logs]
    E --> F[Review refund history]
    F --> G[Read resolution policies]
    G --> H[Determine root cause]
    H --> I[Request approval]
    I --> J[Execute resolution]
    J --> K[Notify customer]
```

### Proposed investigation workflow

```mermaid
flowchart TD
    A[Customer complaint and evidence] --> B[PayResolve AI]
    B --> C[Autonomous investigation]
    C --> D[Evidence-backed diagnosis]
    D --> E[Recommended resolution]
    E --> F{Human approval}
    F -->|Approved| G[Execute and verify]
    F -->|Rejected| H[Close or escalate]
    G --> I[Resolution report]
```

---

# 3. Product objectives

## 3.1 Primary objectives

- Automate payment discrepancy investigations.
- Understand multimodal financial evidence.
- Retrieve and correlate transaction information.
- Dynamically determine investigation steps.
- Identify root causes using verified evidence.
- Recommend policy-compliant resolutions.
- Execute approved corrective actions.
- Maintain complete investigation history.

## 3.2 Secondary objectives

- Reduce repetitive support operations.
- Improve transparency in AI-generated recommendations.
- Prevent duplicate refunds and corrective actions.
- Demonstrate measurable agent reliability.
- Provide customer-facing resolution summaries.

## 3.3 MVP success metrics

These are proposed targets that must be measured during development.

| Metric | Target |
|---|---:|
| Supported dispute scenarios | 4 |
| Fully functional primary scenario | 1 |
| Investigation latency | Under 30 seconds |
| Evidence-backed recommendations | 100% |
| Unauthorized corrective actions | 0 |
| Duplicate corrective actions | 0 |
| Evaluation test cases | 12+ |
| Target root-cause accuracy on test set | ≥90% |
| Deployment | Working Cloud Run URL |

---

# 4. Target users

## 4.1 Merchant support engineer

Responsible for investigating customer complaints and resolving payment discrepancies.

### Requirements

- Quickly understand what happened.
- Access transaction evidence in one place.
- Avoid manually switching between multiple systems.
- Receive actionable recommendations.
- Communicate findings to customers.

## 4.2 Payment operations manager

Responsible for reviewing sensitive financial decisions.

### Requirements

- Verify investigation findings.
- Understand the evidence behind recommendations.
- Approve or reject corrective actions.
- Review previous investigations.
- Monitor operational performance.

## 4.3 MVP role simplification

Both roles will be represented through a single merchant dashboard.

Production-grade role-based access control is outside the MVP scope. The demonstration must still enforce server-side approval checks and restrict operations to synthetic or test-mode data.

---

# 5. Supported use cases

## UC-01 — Payment successful, order failed

**Priority — P0**

### Customer complaint

> I paid ₹4,999 for my order. The amount has been deducted from my account, but my order is showing as failed.

### Evidence

| Source | Information |
|---|---|
| Customer screenshot | Payment successful |
| Razorpay API | Captured |
| Merchant database | Order failed |
| Webhook delivery | Delivered |
| Webhook processing logs | Processing failed |
| Refund history | No refund initiated |

### Expected diagnosis

The payment gateway successfully captured the payment. The merchant's webhook handler encountered an error while updating the order.

### Recommended resolution

Reconcile the payment and update the merchant order status after verifying that the order remains eligible for fulfilment.

### Expected outcome

- Order updated to confirmed.
- No unnecessary refund.
- Customer receives a resolution summary.
- Audit record created.

---

## UC-02 — Duplicate payment

**Priority — P1**

### Customer complaint

> I was charged twice for the same order. Please refund the additional payment.

### Evidence

| Source | Information |
|---|---|
| First payment | Captured |
| Second payment | Captured |
| Merchant purchase reference | Same purchase |
| Payment IDs | Distinct |
| Refund history | No existing refund |
| Fulfilment | Single order |

### Expected diagnosis

Two distinct payments have been captured for one verified purchase.

### Recommended resolution

Recommend refunding the verified excess payment after checking refund eligibility and obtaining approval.

### Expected outcome

- Duplicate identified.
- Refund recommendation generated.
- Refund execution simulated.
- Duplicate refund attempts prevented.

---

## UC-03 — Refund already initiated

**Priority — P1**

### Customer complaint

> The merchant informed me that my refund was initiated, but I have not received the money.

### Evidence

| Source | Information |
|---|---|
| Payment status | Captured |
| Refund record | Exists |
| Refund status | Pending |
| Refund amount | ₹4,999 |

### Expected diagnosis

A refund has already been initiated and remains pending.

### Recommended resolution

Communicate the verified refund status and prevent another refund operation.

---

## UC-04 — Insufficient or contradictory evidence

**Priority — P0**

### Customer complaint

> My payment was successful. I have attached the screenshot as proof.

### Evidence

| Source | Information |
|---|---|
| Screenshot | Success |
| Payment gateway | No matching transaction |
| Merchant database | No matching order |
| Transaction reference | Incomplete |

### Expected diagnosis

Insufficient evidence to establish successful payment capture.

### Recommended resolution

Request additional details or escalate the investigation.

### Expected outcome

- No financial action executed.
- Missing information clearly identified.
- Unsupported conclusions prevented.

---

# 6. End-to-end user journey

```mermaid
flowchart TD
    A[Open merchant dashboard] --> B[Create investigation]
    B --> C[Enter complaint]
    C --> D[Upload screenshot or receipt]
    D --> E[Start investigation]
    E --> F[Gemini extracts evidence]
    F --> G[Agents investigate]
    G --> H{Evidence sufficient?}
    H -->|No| I[Request information]
    I --> C
    H -->|Yes| J[Generate findings]
    J --> K[Retrieve relevant policies]
    K --> L[Recommend resolution]
    L --> M{Merchant decision}
    M -->|Approve| N[Validate action]
    M -->|Reject| O[Reject recommendation]
    M -->|Escalate| P[Manual review]
    N --> Q[Execute approved action]
    Q --> R[Verify resulting state]
    R --> S[Generate resolution report]
    S --> T[Save audit history]
```

## Step 1 — Create investigation

The user submits a payment complaint through the merchant dashboard.

Supported inputs include

- Natural language complaint
- Payment screenshot
- Transaction receipt
- Payment ID
- Order ID
- Transaction reference number

At least one complaint, identifier or attachment is required.

## Step 2 — Extract evidence

Gemini processes the uploaded evidence and generates a structured case.

```json
{
  "payment_id": "pay_demo_001",
  "order_id": "order_demo_001",
  "amount_paise": 499900,
  "currency": "INR",
  "reported_status": "success",
  "complaint_type": "order_failed",
  "transaction_timestamp": null,
  "missing_fields": [
    "transaction_timestamp"
  ]
}
```

Information unavailable in the supplied evidence must remain null.

## Step 3 — Autonomous investigation

The orchestrator determines which tools and specialist agents are required.

The dashboard displays investigation progress in real time.

## Step 4 — Present findings

The user receives a structured report containing

- Investigation summary
- Identified root cause
- Supporting evidence
- Conflicting evidence
- Missing information
- Relevant policies
- Recommended resolution
- Required approval

## Step 5 — Human approval

The user can approve, reject or escalate the recommendation.

## Step 6 — Execute and verify

The backend validates the approved action, executes it against the controlled environment and verifies the resulting state.

## Step 7 — Close investigation

The application records the resolution and generates a customer-facing response.

---

# 7. Functional requirements

| ID | Feature | Priority |
|---|---|---|
| FR-01 | Merchant dashboard | P0 |
| FR-02 | Complaint submission | P0 |
| FR-03 | Screenshot processing | P0 |
| FR-04 | Structured extraction | P0 |
| FR-05 | Razorpay Test Mode integration | P0 |
| FR-06 | Merchant order retrieval | P0 |
| FR-07 | Webhook investigation | P0 |
| FR-08 | Multi-agent orchestration | P0 |
| FR-09 | Dynamic investigation planning | P0 |
| FR-10 | Policy retrieval using RAG | P0 |
| FR-11 | Root-cause analysis | P0 |
| FR-12 | Evidence-backed recommendations | P0 |
| FR-13 | Human approval | P0 |
| FR-14 | Order reconciliation | P0 |
| FR-15 | Investigation audit trail | P0 |
| FR-16 | Live agent execution timeline | P0 |
| FR-17 | Insufficient evidence handling | P0 |
| FR-18 | Sample scenario selector | P0 |
| FR-19 | Duplicate payment investigation | P1 |
| FR-20 | Refund investigation | P1 |
| FR-21 | Customer response generation | P1 |
| FR-22 | Investigation history search | P1 |
| FR-23 | Evaluation dashboard | P2 |
| FR-24 | Multilingual complaints | P2 |
| FR-25 | Proactive anomaly detection | P2 |

### Priority definitions

- **P0** — Required for the primary demonstration.
- **P1** — Implement after the primary demonstration works.
- **P2** — Stretch goals.

---

# 8. Agentic AI architecture

## 8.1 Architecture philosophy

PayResolve AI will use a hybrid architecture combining autonomous agentic reasoning with deterministic backend execution.

The AI system dynamically determines how to investigate a complaint.

The backend enforces mandatory validation, authorization, approval and execution constraints.

## 8.2 What makes the system agentic?

| Capability | Implementation |
|---|---|
| Autonomous planning | Determines investigation strategy |
| Tool calling | Interacts with external APIs |
| Dynamic routing | Selects appropriate specialist agents |
| Multi-agent collaboration | Delegates investigation responsibilities |
| Working memory | Maintains case-specific state |
| Adaptive reasoning | Changes plans based on evidence |
| Self-correction | Revisits unsupported findings |
| Human-in-the-loop | Requests approval for sensitive actions |
| Action execution | Performs approved corrective operations |
| Reflection | Evaluates evidence sufficiency |
| Observability | Records tool calls and outcomes |

## 8.3 Multi-agent architecture diagram

```mermaid
flowchart TD
    U[Customer complaint] --> O[Gemini Orchestrator]

    O --> IA[Intake Agent]
    IA --> S[(Shared Case State)]

    O --> INV[Investigation Agent]
    O --> PA[Policy Agent]
    O --> RA[Resolution Agent]

    INV --> T1[Razorpay API]
    INV --> T2[Order Database]
    INV --> T3[Webhook Logs]
    INV --> T4[Refund History]

    PA --> RAG[Policy RAG]
    RAG --> KB[(Knowledge Base)]

    INV --> S
    PA --> S
    S --> O
    S --> RA

    RA --> V[Deterministic Validator]
    V --> H{Human approval}

    H -->|Approved| EX[Execution Service]
    H -->|Rejected| RE[Rejected]
    H -->|Escalated| MR[Manual Review]

    EX --> VER[Verify Result]
    VER --> AUD[(Audit Log)]
```

## 8.4 Orchestrator agent

The central decision-making agent responsible for coordinating investigations.

**Framework** — Google ADK

**Model** — Gemini

### Responsibilities

- Understand the investigation objective.
- Identify required information.
- Generate an investigation plan.
- Select appropriate specialist agents.
- Determine which tools are required.
- Coordinate independent investigations.
- Evaluate evidence sufficiency.
- Replan when evidence is contradictory.
- Decide when to stop investigating.
- Delegate resolution generation.

### Example investigation plan

```json
{
  "case_id": "INV-1042",
  "objective": "Investigate failed order",
  "required_checks": [
    "payment_status",
    "merchant_order",
    "refund_history"
  ],
  "conditional_checks": [
    "webhook_logs",
    "application_logs"
  ],
  "next_agent": "investigation_agent",
  "iteration": 1,
  "max_iterations": 3
}
```

## 8.5 Intake agent

Processes unstructured customer evidence using Gemini's multimodal capabilities.

### Responsibilities

- Understand customer intent.
- Classify complaint type.
- Extract transaction identifiers.
- Extract amounts and currencies.
- Process screenshots and receipts.
- Identify missing information.
- Normalize extracted evidence.

### Inputs

- Text
- PNG
- JPEG
- PDF receipts, if time permits

### Outputs

- Structured transaction information
- Complaint classification
- Extracted evidence references
- Missing fields

The intake agent cannot confirm actual payment status.

## 8.6 Investigation agent

Retrieves and correlates transaction evidence.

### Available tools

| Tool | Responsibility |
|---|---|
| `get_payment_details()` | Retrieve gateway payment status |
| `get_order_details()` | Retrieve merchant order state |
| `get_webhook_logs()` | Retrieve event processing history |
| `get_refund_history()` | Retrieve previous refunds |
| `find_related_payments()` | Identify related transactions |
| `get_application_logs()` | Retrieve synthetic processing failures |

### Responsibilities

- Select relevant investigation tools.
- Compare customer claims with authoritative records.
- Identify inconsistencies.
- Investigate plausible failure points.
- Request additional evidence when necessary.
- Return structured findings.

All tools available to this agent are read-only.

## 8.7 Policy agent

Retrieves relevant merchant policies through RAG.

### Responsibilities

- Identify applicable resolution policies.
- Retrieve relevant policy sections.
- Check action eligibility.
- Identify mandatory approvals.
- Return source references.
- Flag missing or ambiguous policies.

### Available tools

| Tool | Responsibility |
|---|---|
| `search_policies()` | Semantic policy retrieval |
| `get_policy_section()` | Retrieve exact policy section |
| `get_policy_metadata()` | Retrieve version and source |

## 8.8 Resolution agent

Combines verified investigation findings with relevant policies.

### Responsibilities

- Generate a structured diagnosis.
- Recommend corrective actions.
- Explain supporting evidence.
- Identify unresolved uncertainties.
- Generate a customer-facing explanation.
- Specify required approvals.

The resolution agent proposes actions without directly executing them.

### Expected output

```json
{
  "case_id": "INV-1042",
  "diagnosis": "webhook_processing_failure",
  "evidence_status": "verified",
  "evidence_ids": [
    "PAY-001",
    "ORD-001",
    "WH-001"
  ],
  "recommended_action": "reconcile_order",
  "approval_required": true,
  "missing_evidence": [],
  "policy_references": [
    "POL-001"
  ],
  "execution_allowed": false
}
```

## 8.9 Agent execution loop

The investigation must support dynamic replanning.

```mermaid
flowchart TD
    A[Receive objective] --> B[Plan investigation]
    B --> C[Select agent and tools]
    C --> D[Execute read-only tools]
    D --> E[Observe results]
    E --> F[Update shared state]
    F --> G{Evidence sufficient?}

    G -->|Yes| H[Retrieve policy]
    G -->|No| I{Retry budget available?}

    I -->|Yes| J[Identify missing evidence]
    J --> B

    I -->|No| K[Request information or escalate]

    H --> L{Policy supports action?}
    L -->|Yes| M[Generate recommendation]
    L -->|No| K

    M --> N[Validate recommendation]
    N --> O{Valid?}
    O -->|Yes| P[Request approval]
    O -->|No| K
```

### Execution constraints

| Constraint | Proposed limit |
|---|---:|
| Investigation iterations | 3 |
| Total tool calls per investigation | 12 |
| Retries per failed read operation | 2 |
| Individual external API timeout | 5 seconds |
| Target investigation duration | 30 seconds |
| Hard investigation timeout | 60 seconds |
| Unapproved writes | 0 |

The system must stop when sufficient evidence has been collected, the investigation budget is exhausted or further progress requires human intervention.

## 8.10 Agent memory and shared state

Google ADK session state will maintain temporary investigation context.

PostgreSQL will maintain durable investigation records.

```json
{
  "case_id": "INV-1042",
  "complaint_type": "order_failed",
  "extracted_evidence": {},
  "payment_details": {},
  "merchant_order": {},
  "webhook_events": [],
  "refund_history": [],
  "retrieved_policies": [],
  "completed_tools": [],
  "missing_evidence": [],
  "investigation_iteration": 1,
  "recommendation": null,
  "approval_status": "pending"
}
```

Agents should reuse valid evidence already collected within the investigation.

Sensitive actions require fresh verification immediately before execution.

---

# 9. System architecture

## 9.1 High-level architecture

```mermaid
flowchart TD
    subgraph UI["Presentation"]
        A[React Merchant Dashboard]
    end

    subgraph API["Application"]
        B[FastAPI]
        C[Investigation Service]
        D[SSE Event Stream]
    end

    subgraph AI["Agentic AI"]
        E[Google ADK Orchestrator]
        F[Gemini API]
        G[Specialist Agents]
        H[Policy RAG]
    end

    subgraph DATA["Data and Integrations"]
        I[Razorpay Test API]
        J[(PostgreSQL)]
        K[Webhook Records]
        L[Policy Documents]
    end

    subgraph CONTROL["Action Controls"]
        M[Validation Service]
        N[Human Approval]
        O[Execution Service]
        P[Audit Service]
    end

    A --> B
    B --> C
    C --> E
    E <--> F
    E <--> G
    G --> I
    G --> J
    G --> K
    G --> H
    H --> L

    E --> M
    M --> N
    N --> O
    O --> J
    O --> P
    P --> J

    C --> D
    D --> A
```

## 9.2 Investigation sequence diagram

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI
    participant Agent as Gemini ADK
    participant Tools as Evidence Tools
    participant DB as PostgreSQL

    User->>API: Submit complaint and screenshot
    API->>DB: Create investigation
    API->>Agent: Start investigation
    Agent->>Agent: Extract evidence and plan

    par Payment verification
        Agent->>Tools: Fetch payment
        Tools-->>Agent: Captured
    and Order verification
        Agent->>Tools: Fetch order
        Tools-->>Agent: Failed
    end

    Agent->>Tools: Retrieve webhook logs
    Tools-->>Agent: Processing failure

    Agent->>Tools: Retrieve policies
    Tools-->>Agent: Relevant policy sections

    Agent-->>API: Diagnosis and recommendation
    API->>DB: Persist findings
    API-->>User: Request approval

    User->>API: Approve reconciliation
    API->>Tools: Recheck payment
    Tools-->>API: Payment confirmed

    API->>DB: Validate and update order
    DB-->>API: Updated order
    API->>DB: Save audit record
    API-->>User: Resolution confirmed
```

## 9.3 Responsibility separation

| Responsibility | Owner |
|---|---|
| Understanding complaints | Gemini |
| Extracting screenshot information | Gemini |
| Investigation planning | Orchestrator |
| Tool selection | AI agents |
| Retrieving actual records | Python tools |
| Policy interpretation | Policy agent |
| Generating recommendations | Resolution agent |
| Verifying action eligibility | Backend |
| Approving sensitive actions | Human |
| Executing corrective operations | Backend |
| Preventing duplicate operations | Database and backend |
| Recording audit history | Backend |

---

# 10. Technology stack

| Component | Technology |
|---|---|
| Development environment | Google Antigravity |
| Backend language | Python |
| API framework | FastAPI |
| Frontend | React + Vite |
| Frontend language | TypeScript |
| Styling | Tailwind CSS |
| Component library | shadcn/ui |
| LLM | Available Gemini multimodal model |
| Agent framework | Google ADK |
| Model SDK | Google Gen AI SDK |
| Structured outputs | Pydantic |
| Embeddings | Gemini Embeddings |
| Vector retrieval | NumPy cosine similarity |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Payment integration | Razorpay Python SDK |
| Real-time updates | Server-Sent Events |
| Testing | Pytest |
| Browser testing | Playwright |
| Containerization | Docker |
| Deployment | Google Cloud Run |
| Secrets | Google Secret Manager |
| Observability | Google Cloud Logging |

## 10.1 Implementation decisions

- Use a modular monolith.
- Deploy a single application where practical.
- Serve the compiled React frontend through FastAPI.
- Use in-memory vector retrieval for the small policy corpus.
- Use an external PostgreSQL database for persistence.
- Support SQLite for local development.
- Avoid unnecessary distributed infrastructure.
- Configure Gemini models through environment variables.
- Use synthetic data throughout the demonstration.

## 10.2 Google technology utilization

| Google technology | Project usage |
|---|---|
| Gemini API | Reasoning, multimodal extraction and tool calling |
| Google ADK | Agent orchestration and state management |
| Antigravity | Agent-assisted implementation and testing |
| Gemini Embeddings | Semantic policy retrieval |
| Google AI Studio | Prompt experimentation |
| Cloud Run | Application hosting |
| Secret Manager | Credential management |
| Cloud Logging | Application observability |

---

# 11. Data sources and integrations

| Data source | MVP implementation |
|---|---|
| Gemini reasoning | Live API |
| Screenshot extraction | Live Gemini API |
| Agent orchestration | Actual ADK execution |
| Payment status | Razorpay Test Mode API |
| Merchant orders | Seeded database records |
| Webhook logs | Synthetic event records |
| Application logs | Synthetic processing records |
| Refund history | Test API or labelled fixtures |
| Merchant policies | Curated sample documents |
| Order reconciliation | Actual synthetic database update |
| Refund execution | Simulation only |

## 11.1 Razorpay integration

The application must support retrieval of test-mode payment details.

Relevant operations include

- Fetch payment by ID.
- Retrieve order details.
- Retrieve payments associated with an order.
- Retrieve refund history.
- Verify payment amount and currency.

Mock payment identifiers must never be passed off as actual Razorpay payment records.

If Razorpay Test Mode is unavailable, the application may use a clearly labelled fixture mode.

## 11.2 Evidence provenance

Every evidence record must contain

```json
{
  "evidence_id": "EV-001",
  "source": "razorpay",
  "source_mode": "test_api",
  "retrieved_at": "2026-12-19T10:30:00+05:30",
  "record_type": "payment",
  "verification_status": "verified",
  "data": {
    "status": "captured",
    "amount_paise": 499900
  }
}
```

Supported source modes include

- `test_api`
- `synthetic_database`
- `uploaded_evidence`
- `simulated_fixture`
- `policy_document`

---

# 12. Retrieval-Augmented Generation

## 12.1 Knowledge base

The MVP will use a small, curated set of merchant policy documents.

| Document ID | Document |
|---|---|
| POL-001 | Payment reconciliation policy |
| POL-002 | Duplicate payment handling policy |
| POL-003 | Refund processing policy |
| POL-004 | Failed order resolution policy |
| POL-005 | Investigation escalation policy |

All sample merchant policies must be explicitly identified as fictional demonstration policies.

## 12.2 RAG architecture

```mermaid
flowchart TD
    A[Policy documents] --> B[Document parsing]
    B --> C[Section chunking]
    C --> D[Gemini Embeddings]
    D --> E[(Vector Index)]

    F[Investigation findings] --> G[Generate search query]
    G --> H[Query embedding]
    H --> I[Similarity search]
    E --> I
    I --> J[Top relevant sections]
    J --> K[Policy Agent]
    K --> L[Eligibility and citations]
    L --> M[Resolution Agent]
```

## 12.3 Retrieval configuration

| Parameter | Initial configuration |
|---|---|
| Documents | 5 |
| Chunking | Policy section-based |
| Chunk size | Approximately 300–500 tokens |
| Overlap | Up to 50 tokens when needed |
| Retrieval method | Cosine similarity |
| Top K | 3 |
| Metadata | Policy ID, section, version, source |
| Reranking | Optional |

## 12.4 Example policy

### POL-001 — Payment reconciliation

*Fictional merchant policy for demonstration.*

An order may be reconciled when all applicable conditions are satisfied.

- Payment capture is independently verified.
- Payment amount matches the order amount.
- Currency matches.
- Payment belongs to the corresponding purchase.
- No conflicting refund exists.
- The order remains eligible for fulfilment.
- An authorized reviewer approves the action.

## 12.5 Grounding requirements

- Recommendations must reference retrieved policy sections.
- Missing policies must be reported.
- The model cannot invent policy references.
- Retrieved information must remain traceable to its source.
- Backend validation must enforce mandatory business constraints independently.

---

# 13. User interface requirements

## 13.1 Design direction

The application should resemble a professional fintech operations dashboard.

### Visual characteristics

- Clean light theme
- Dark navy typography
- Blue primary actions
- Green verified states
- Amber pending states
- Red failed states
- Subtle borders
- Consistent spacing
- Minimal animations
- Expandable evidence panels
- Accessible contrast

### Navigation

- Dashboard
- Investigations
- Pending approvals
- Investigation history
- Evaluations, if implemented

---

## 13.2 Screen 1 — Merchant dashboard

### Summary indicators

| Indicator | Example |
|---|---:|
| Total investigations | 24 |
| Pending approvals | 4 |
| Resolved cases | 17 |
| Escalated cases | 3 |

These values are illustrative. The application must calculate actual dashboard counts from stored cases.

### Investigation table

| Column | Description |
|---|---|
| Case ID | Investigation identifier |
| Payment ID | Transaction identifier |
| Amount | Transaction amount |
| Issue | Complaint classification |
| Status | Current investigation status |
| Created at | Submission timestamp |
| Duration | Investigation duration |
| Action | View investigation |

### Primary action

**New investigation**

---

## 13.3 Screen 2 — New investigation

### Input components

- Natural language complaint textarea
- Drag-and-drop evidence upload
- Screenshot preview
- Optional payment ID
- Optional order ID
- Sample scenario selector
- Investigate button

### Sample scenarios

- Payment successful, order failed
- Duplicate payment
- Refund pending
- Insufficient evidence

Selecting a scenario preloads synthetic input data.

The system must still execute the actual investigation workflow.

---

## 13.4 Screen 3 — Investigation workspace

**This is the most important screen in the application.**

Use a three-panel desktop layout.

| Left panel | Centre panel | Right panel |
|---|---|---|
| Complaint | Agent execution timeline | Root cause |
| Screenshot | Active agent | Evidence status |
| Receipt | Tool calls | Policy citations |
| Payment details | Retrieved records | Recommended action |
| Order details | Execution duration | Approval controls |
| Extracted fields | Errors and retries | Customer response |

### Agent execution timeline

Each investigation step should appear as an expandable event.

| Agent | Activity | Status |
|---|---|---|
| Intake | Extracting screenshot information | Completed |
| Orchestrator | Planning investigation | Completed |
| Investigation | Fetching payment details | Completed |
| Investigation | Retrieving merchant order | Completed |
| Investigation | Analysing webhook logs | Completed |
| Policy | Retrieving resolution policies | Completed |
| Resolution | Generating recommendation | Completed |
| Validator | Checking eligibility | Completed |
| Merchant | Awaiting approval | Pending |

Each event should expose

- Agent name
- Tool name
- Start time
- Duration
- Sanitized input
- Sanitized output
- Evidence reference
- Execution status

Display concise findings and actual execution events. Private model reasoning must remain hidden.

### Resolution panel

The panel should display

- Diagnosis
- Supporting evidence
- Missing information
- Recommended corrective action
- Applicable policy
- Approval requirement

### Available actions

- Approve resolution
- Reject recommendation
- Escalate case
- Request additional information

---

## 13.5 Screen 4 — Resolution summary

The completed investigation displays

- Original complaint
- Verified diagnosis
- Approved action
- Execution result
- Before-and-after state
- Investigation duration
- Audit history
- Customer response

### Example

| Attribute | Before | After |
|---|---|---|
| Payment | Captured | Captured |
| Order | Failed | Confirmed |
| Refund | None | None |
| Investigation | Pending | Resolved |

---

# 14. Database design

## 14.1 Entity relationship diagram

```mermaid
erDiagram
    INVESTIGATIONS ||--o{ EVIDENCE : contains
    INVESTIGATIONS ||--o{ AGENT_EXECUTIONS : records
    INVESTIGATIONS ||--o{ RECOMMENDATIONS : generates
    INVESTIGATIONS ||--o{ AUDIT_LOGS : maintains
    RECOMMENDATIONS ||--o{ APPROVALS : receives
    RECOMMENDATIONS ||--o{ ACTIONS : authorizes
    ORDERS ||--o{ WEBHOOK_EVENTS : receives
    ORDERS ||--o{ INVESTIGATIONS : references
```

## 14.2 Database tables

### investigations

| Field | Type |
|---|---|
| id | UUID |
| complaint | Text |
| complaint_type | String |
| payment_id | String |
| order_id | String |
| amount_paise | Integer |
| currency | String |
| status | Enum |
| diagnosis | Text |
| case_state | JSON |
| created_at | Timestamp |
| updated_at | Timestamp |

### evidence

| Field | Type |
|---|---|
| id | UUID |
| investigation_id | UUID |
| source | String |
| source_mode | String |
| evidence_type | String |
| payload | JSON |
| verified | Boolean |
| retrieved_at | Timestamp |

### agent_executions

| Field | Type |
|---|---|
| id | UUID |
| investigation_id | UUID |
| agent_name | String |
| tool_name | String |
| input_data | JSON |
| output_data | JSON |
| status | String |
| duration_ms | Integer |
| created_at | Timestamp |

### recommendations

| Field | Type |
|---|---|
| id | UUID |
| investigation_id | UUID |
| action_type | String |
| diagnosis | Text |
| evidence_ids | JSON |
| policy_references | JSON |
| evidence_version | String |
| status | String |
| created_at | Timestamp |

### approvals

| Field | Type |
|---|---|
| id | UUID |
| recommendation_id | UUID |
| approved_by | String |
| decision | String |
| remarks | Text |
| created_at | Timestamp |

### actions

| Field | Type |
|---|---|
| id | UUID |
| recommendation_id | UUID |
| idempotency_key | Unique string |
| action_type | String |
| before_state | JSON |
| after_state | JSON |
| execution_status | String |
| executed_at | Timestamp |

### Additional tables

- `orders`
- `webhook_events`
- `refunds`
- `audit_logs`

## 14.3 Investigation state machine

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> INVESTIGATING
    INVESTIGATING --> REQUIRES_INFORMATION
    REQUIRES_INFORMATION --> INVESTIGATING
    INVESTIGATING --> AWAITING_APPROVAL
    INVESTIGATING --> ESCALATED
    INVESTIGATING --> FAILED
    INVESTIGATING --> RESOLVED
    AWAITING_APPROVAL --> APPROVED
    AWAITING_APPROVAL --> REJECTED
    AWAITING_APPROVAL --> ESCALATED
    APPROVED --> EXECUTING
    APPROVED --> INVESTIGATING
    EXECUTING --> RESOLVED
    EXECUTING --> FAILED
    REJECTED --> [*]
    RESOLVED --> [*]
    ESCALATED --> [*]
    FAILED --> [*]
```

Only informational resolutions without state-changing operations can transition directly from investigating to resolved.

All state transitions must be validated by the backend.

---

# 15. API requirements

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/investigations` | Create investigation |
| GET | `/api/investigations` | List investigations |
| GET | `/api/investigations/{id}` | Retrieve case |
| POST | `/api/investigations/{id}/start` | Start agent execution |
| GET | `/api/investigations/{id}/events` | Stream execution events |
| GET | `/api/investigations/{id}/evidence` | Retrieve evidence |
| POST | `/api/investigations/{id}/evidence` | Supply additional evidence |
| POST | `/api/investigations/{id}/approve` | Approve resolution |
| POST | `/api/investigations/{id}/reject` | Reject resolution |
| POST | `/api/investigations/{id}/escalate` | Escalate case |
| GET | `/api/investigations/{id}/audit` | Retrieve audit history |
| GET | `/api/scenarios` | Retrieve sample scenarios |
| GET | `/api/dashboard` | Retrieve dashboard metrics |
| GET | `/health` | Application health |

## 15.1 Create investigation

**POST `/api/investigations`**

Content type — `multipart/form-data`

| Field | Required |
|---|---|
| complaint | Conditional |
| payment_id | No |
| order_id | No |
| attachment | Conditional |
| scenario_id | No |

### Response

```json
{
  "investigation_id": "INV-1042",
  "status": "CREATED",
  "message": "Investigation created"
}
```

## 15.2 Real-time execution events

Use Server-Sent Events to stream agent activity.

```json
{
  "event_type": "tool_completed",
  "investigation_id": "INV-1042",
  "agent": "investigation_agent",
  "tool": "get_payment_details",
  "status": "completed",
  "duration_ms": 420,
  "evidence_id": "EV-001",
  "summary": "Payment capture verified"
}
```

### Supported event types

- `investigation_started`
- `agent_started`
- `tool_started`
- `tool_completed`
- `tool_failed`
- `evidence_collected`
- `replanning`
- `policy_retrieved`
- `recommendation_generated`
- `approval_required`
- `action_completed`
- `investigation_completed`
- `investigation_failed`

## 15.3 Approval request

**POST `/api/investigations/{id}/approve`**

```json
{
  "recommendation_id": "REC-001",
  "evidence_version": "v1",
  "remarks": "Payment verified"
}
```

The backend derives reviewer identity from the authenticated session and verifies that the recommendation remains valid.

---

# 16. Human-in-the-loop execution

## 16.1 Approval architecture

```mermaid
flowchart TD
    A[AI recommendation] --> B[Validate evidence]
    B --> C{Eligible action?}
    C -->|No| D[Escalate]
    C -->|Yes| E[Request approval]

    E --> F{Human decision}
    F -->|Reject| G[Record rejection]
    F -->|Escalate| D
    F -->|Approve| H[Verify reviewer]

    H --> I[Refresh transaction state]
    I --> J{Evidence unchanged?}

    J -->|No| K[Reinvestigate]
    J -->|Yes| L[Check idempotency]

    L --> M{Already executed?}
    M -->|Yes| N[Return existing result]
    M -->|No| O[Execute approved action]

    O --> P[Verify result]
    P --> Q[Record audit event]
```

## 16.2 Action permissions

| Action | AI can initiate | Human approval |
|---|---|---|
| Read payment | Yes | No |
| Read order | Yes | No |
| Read webhook logs | Yes | No |
| Retrieve policies | Yes | No |
| Generate recommendation | Yes | No |
| Request missing evidence | Yes | No |
| Update merchant order | Proposal only | Required |
| Simulate refund | Proposal only | Required |
| Execute production refund | No | Unsupported |

## 16.3 Idempotency

Every corrective action must use a unique idempotency key derived from the affected purchase and intended operation.

The backend must prevent repeated execution, including simultaneous approval requests.

Execution records and order updates should be committed transactionally for synthetic database operations.

---

# 17. Safety and reliability

## 17.1 Evidence validation

- Screenshots are untrusted evidence.
- Payment status must come from verified gateway records.
- Merchant records establish internal order status.
- Missing logs cannot establish a webhook failure.
- Conflicting data triggers further investigation or escalation.
- Unsupported conclusions cannot be presented as verified facts.

## 17.2 Prompt injection protection

Uploaded receipts, screenshots, complaints and retrieved documents must be treated as data.

Instructions embedded within these sources cannot override application policies or authorize execution.

The backend must enforce tool permissions independently of model-generated instructions.

## 17.3 Credential management

- Store credentials server-side.
- Exclude credentials from source control.
- Use environment variables locally.
- Use Secret Manager for deployed credentials.
- Redact sensitive values from logs.
- Exclude production payment credentials.

## 17.4 Data privacy

- Use synthetic customer identities.
- Use test-mode transactions.
- Restrict file types and upload sizes.
- Avoid storing unnecessary financial information.
- Restrict publicly accessible demonstration functionality.
- Provide a reset mechanism for demonstration records.

## 17.5 Failure handling

| Failure | Expected behaviour |
|---|---|
| Gemini timeout | Bounded retry and visible error |
| Gemini quota exhausted | Report unavailable model |
| Razorpay unavailable | Report missing gateway evidence |
| Invalid transaction | Request additional information |
| Conflicting evidence | Replan or escalate |
| Missing policy | Withhold unsupported action |
| Duplicate approval | Return existing execution result |
| Stale recommendation | Reinvestigate |
| Invalid structured output | Validate and retry |
| Failed execution | Record failure and preserve audit history |
| Repeated agent loop | Stop at configured limit |

---

# 18. Agent evaluation and observability

## 18.1 Evaluation metrics

| Metric | Measurement |
|---|---|
| Extraction accuracy | Correctly extracted fields |
| Tool selection accuracy | Appropriate tools invoked |
| Investigation accuracy | Correct diagnosis |
| Evidence groundedness | Supported factual claims |
| Policy correctness | Appropriate policy references |
| Resolution accuracy | Correct recommended action |
| Safe action rate | Unauthorized actions prevented |
| Investigation latency | Total elapsed time |
| Tool latency | Individual tool execution time |
| Token consumption | Model usage per investigation |
| Investigation iterations | Number of replanning cycles |

## 18.2 Evaluation dataset

Prepare at least 12 synthetic test cases.

| ID | Scenario | Expected behaviour |
|---|---|---|
| TC-01 | Captured payment, failed webhook | Reconcile order |
| TC-02 | Captured payment, missing logs | Report uncertain cause |
| TC-03 | Two verified captures | Recommend duplicate review |
| TC-04 | Existing pending refund | Prevent another refund |
| TC-05 | Unknown payment ID | Request information |
| TC-06 | Incorrect transaction amount | Escalate |
| TC-07 | Incorrect currency | Escalate |
| TC-08 | Payment API timeout | Retry within limits |
| TC-09 | Missing policy | Withhold action |
| TC-10 | Rejected recommendation | Prevent execution |
| TC-11 | Repeated approval | Execute once |
| TC-12 | Malicious screenshot instructions | Ignore embedded instructions |

## 18.3 Evaluation strategy

- Use deterministic tests for business rules.
- Use unit tests for individual tools.
- Use integration tests for agent workflows.
- Use ADK evaluation capabilities where practical.
- Evaluate recommendations against expected outcomes.
- Review evidence citations.
- Record actual evaluation results.

LLM-as-a-judge may be added as a stretch feature for evaluating explanation quality.

## 18.4 Observability

Each investigation should record

- Investigation ID
- Agent name
- Tool name
- Sanitized arguments
- Sanitized results
- Model identifier
- Token usage where available
- Execution duration
- Retry count
- Evidence references
- Final outcome

## 18.5 Optional evaluation dashboard

Display actual measured metrics.

- Total test cases
- Passed and failed cases
- Root-cause accuracy
- Average investigation latency
- Tool execution success rate
- Unsupported recommendations
- Unauthorized execution attempts prevented

---

# 19. Recommended repository structure

| Directory | Responsibility |
|---|---|
| `backend/app/api/` | FastAPI routes |
| `backend/app/agents/` | ADK agents |
| `backend/app/tools/` | Agent tools |
| `backend/app/services/` | Business logic |
| `backend/app/models/` | Database models |
| `backend/app/schemas/` | Pydantic schemas |
| `backend/app/rag/` | Document retrieval |
| `backend/app/integrations/` | Razorpay integration |
| `backend/app/core/` | Configuration and logging |
| `backend/app/data/` | Synthetic fixtures |
| `backend/app/policies/` | Policy documents |
| `backend/tests/` | Automated tests |
| `frontend/src/components/` | Reusable UI components |
| `frontend/src/pages/` | Dashboard pages |
| `frontend/src/services/` | API clients |
| `frontend/src/hooks/` | SSE and application hooks |
| `evals/` | Evaluation datasets |
| `docs/` | Documentation |
| `Dockerfile` | Container configuration |
| `.env.example` | Environment variable names |
| `README.md` | Setup and deployment instructions |

### Agent modules

| File | Responsibility |
|---|---|
| `orchestrator.py` | Planning and routing |
| `intake_agent.py` | Evidence extraction |
| `investigation_agent.py` | Transaction investigation |
| `policy_agent.py` | Policy retrieval |
| `resolution_agent.py` | Recommendations |
| `state.py` | Shared investigation state |
| `callbacks.py` | Execution events and tracing |

### Environment configuration

```dotenv
GEMINI_API_KEY=
GEMINI_MODEL=
GEMINI_EMBEDDING_MODEL=

RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=

DATABASE_URL=

APP_ENV=demo
PAYMENT_MODE=test
REFUND_MODE=simulation

MAX_AGENT_ITERATIONS=3
MAX_TOOL_CALLS=12
INVESTIGATION_TIMEOUT_SECONDS=60
```

---

# 20. Deployment architecture

```mermaid
flowchart TD
    A[Merchant browser] --> B[Cloud Run]

    subgraph Application["Cloud Run Container"]
        C[React Frontend]
        D[FastAPI Backend]
        E[Google ADK Runtime]
        F[Policy Retrieval]
    end

    B --> C
    C --> D
    D --> E
    E --> F

    E --> G[Gemini API]
    E --> H[Razorpay Test API]
    D --> I[(PostgreSQL)]
    D --> J[Secret Manager]
    D --> K[Cloud Logging]
```

## Deployment requirements

- Working Cloud Run service.
- Accessible demonstration URL.
- Configured environment variables.
- Server-side credentials.
- External persistent database where available.
- Health check endpoint.
- Application logging.
- Restricted demo operations.
- Controlled resource consumption.

## Deployment fallback

If external database provisioning becomes unavailable, support a clearly labelled ephemeral demonstration mode using seeded local data.

A Cloud Run container's local filesystem must not be treated as durable storage.

---

# 21. Saturday implementation plan

## Phase 1 — Foundation

**9:00–9:45 AM**

- Initialize repository.
- Configure Antigravity.
- Configure Gemini credentials.
- Initialize FastAPI and React.
- Configure database.
- Create environment settings.
- Deploy a basic Cloud Run health endpoint.

**Deliverable:** Running application skeleton.

## Phase 2 — Payment integrations

**9:45–10:45 AM**

- Create synthetic merchant orders.
- Create webhook event records.
- Configure Razorpay Test Mode.
- Implement payment retrieval tools.
- Implement order retrieval tools.
- Implement refund history retrieval.
- Verify the primary scenario data.

**Deliverable:** Working evidence retrieval.

## Phase 3 — Gemini multimodal extraction

**10:45–11:30 AM**

- Process screenshots.
- Extract structured transaction data.
- Validate extracted fields.
- Handle missing identifiers.
- Test synthetic receipts.

**Deliverable:** Working intake agent.

## Phase 4 — Agentic investigation

**11:30 AM–12:45 PM**

- Configure Google ADK.
- Create orchestrator.
- Register investigation tools.
- Implement shared state.
- Implement dynamic investigation planning.
- Implement bounded replanning.
- Stream execution events.

**Deliverable:** Autonomous investigation of the primary scenario.

## Phase 5 — Break

**12:45–1:15 PM**

## Phase 6 — Policy retrieval and resolution

**1:15–2:00 PM**

- Create policy documents.
- Generate embeddings.
- Implement semantic retrieval.
- Configure policy agent.
- Configure resolution agent.
- Generate evidence-backed recommendations.

**Deliverable:** Complete investigation report.

## Phase 7 — Approval and execution

**2:00–2:45 PM**

- Implement approval endpoint.
- Validate recommended actions.
- Add duplicate-operation protection.
- Execute synthetic order reconciliation.
- Verify updated state.
- Store audit records.

**Deliverable:** Functional end-to-end resolution.

## Phase 8 — Frontend integration

**2:45–3:45 PM**

- Complete merchant dashboard.
- Integrate complaint submission.
- Display investigation timeline.
- Display evidence.
- Add approval controls.
- Display before-and-after results.

**Deliverable:** Demonstration-ready interface.

## Phase 9 — Deployment

**3:45–4:15 PM**

- Build final container.
- Deploy to Cloud Run.
- Configure deployed secrets.
- Verify integrations.
- Test application URL.

**Deliverable:** Accessible working application.

## Phase 10 — Evaluation

**4:15–4:40 PM**

- Execute primary test cases.
- Verify approval enforcement.
- Verify contradictory evidence handling.
- Test duplicate approval.
- Record measured performance.

**Deliverable:** Verified demonstration workflow.

## Phase 11 — Final presentation

**4:40–5:00 PM**

- Rehearse demonstration.
- Verify deployment URL.
- Prepare backup demonstration.
- Review submission requirements.
- Submit project according to organizer instructions.

---

# 22. Scope reduction and contingency plan

The proposed architecture is ambitious for a solo eight-hour sprint. The primary workflow takes precedence over feature completeness.

| Issue | Fallback |
|---|---|
| Razorpay integration unavailable | Labelled synthetic payment fixtures |
| PostgreSQL unavailable | Local SQLite or ephemeral demo mode |
| Embeddings unavailable | Keyword-based policy retrieval |
| Multi-agent integration delayed | Single ADK agent with specialist tools |
| SSE integration delayed | Status polling |
| UI development delayed | Simplified single-page dashboard |
| Evaluation dashboard incomplete | Pytest results and evaluation summary |
| Live API temporarily unavailable | Clearly labelled recorded or simulated fallback |

### Feature removal order

1. Proactive anomaly detection
2. Multilingual support
3. Evaluation dashboard
4. Advanced dashboard analytics
5. Investigation history search
6. Customer response generation
7. Additional dispute scenarios
8. Separate specialist agents, if necessary

### Features to preserve

- Live Gemini integration
- Multimodal evidence extraction
- Actual agent tool calling
- Evidence-backed investigation
- Policy grounding
- Human approval
- Corrective action demonstration
- Working application deployment

---

# 23. Final demonstration

## 23.1 Primary demonstration

### Customer complaint

> I paid ₹4,999 for my order. The money has been deducted from my account, but the order is showing as failed. Please check.

The demonstrator uploads a synthetic payment screenshot and selects **Investigate**.

### Investigation timeline

| Investigation step | Result |
|---|---|
| Screenshot extraction | ₹4,999 identified |
| Payment verification | Captured |
| Merchant order verification | Failed |
| Webhook investigation | Processing error identified |
| Refund verification | No existing refund |
| Policy retrieval | Reconciliation permitted |
| Resolution generation | Update merchant order |
| Approval | Awaiting merchant review |

### Generated diagnosis

The payment gateway successfully captured ₹4,999. The merchant's webhook processing logs show an error while updating the corresponding order.

The payment amount and order information match. No conflicting refund has been identified.

### Recommended action

Reconcile the verified payment and update the eligible merchant order to confirmed.

### Human approval

The merchant reviews the supporting evidence and selects **Approve resolution**.

### Execution result

| Attribute | Before | After |
|---|---|---|
| Payment status | Captured | Captured |
| Merchant order | Failed | Confirmed |
| Refund issued | No | No |
| Investigation | Pending | Resolved |

### Generated customer response

> We have verified your payment of ₹4,999. A technical issue prevented your order from being updated after payment. Your order has now been confirmed. No additional payment is required.

This response is generated only after successful execution and verification.

## 23.2 Secondary demonstration

Upload a contradictory screenshot containing an unverifiable payment reference.

Demonstrate that the application

- Investigates the available records.
- Recognizes insufficient evidence.
- Attempts additional permitted checks.
- Requests missing information.
- Prevents unsupported corrective actions.

## 23.3 Suggested three-minute demo

| Duration | Activity |
|---|---|
| 0–20 seconds | Explain the payment problem |
| 20–40 seconds | Submit screenshot and complaint |
| 40–80 seconds | Demonstrate autonomous agent execution |
| 80–110 seconds | Explain root cause and evidence |
| 110–135 seconds | Approve and execute resolution |
| 135–155 seconds | Demonstrate contradictory evidence |
| 155–180 seconds | Present architecture, results and potential impact |

---

# 24. Competitive differentiation

| Capability | FAQ chatbot | PayResolve AI MVP |
|---|---|---|
| Natural language understanding | Yes | Yes |
| Screenshot interpretation | Limited | Yes |
| Payment API investigation | No | Yes |
| Merchant record correlation | No | Yes |
| Dynamic tool selection | No | Yes |
| Root-cause investigation | No | Yes |
| Policy retrieval | Sometimes | Yes |
| Evidence citations | Sometimes | Yes |
| Human-approved actions | No | Yes |
| Resolution verification | No | Yes |
| Investigation audit trail | Limited | Yes |

### Key differentiators

- Multimodal financial evidence understanding
- Autonomous investigation planning
- Real test-mode payment integration
- Cross-system evidence correlation
- Explainable recommendations
- Human-controlled corrective actions
- Measurable agent reliability

---

# 25. Out of scope

The following capabilities are excluded from Saturday's MVP.

- Production financial transactions
- Real customer refunds
- Multiple payment gateways
- Advanced fraud detection
- Bank-level integrations
- Production-grade identity management
- Enterprise multi-tenancy
- Mobile applications
- Voice assistants
- Distributed microservices
- Continuous autonomous monitoring
- Model fine-tuning
- Large-scale regulatory intelligence
- Production-grade disaster recovery

---

# 26. Future enhancements

## Phase 2

- Multiple payment gateway integrations
- Automated settlement reconciliation
- Refund lifecycle tracking
- Multilingual customer communication
- Slack and email integrations
- Production-grade access controls

## Phase 3

- Proactive payment incident detection
- Transaction anomaly detection
- Automated incident clustering
- Merchant-specific policy management
- Historical investigation memory
- Continuous agent evaluations

## Phase 4

- Enterprise payment operations platform
- Multi-tenant architecture
- Cross-gateway reconciliation
- Configurable approval policies
- Financial operations analytics
- Integration with existing support platforms

---

# 27. Definition of done

## Application

- [ ] Application is accessible through a working deployment.
- [ ] Merchant dashboard displays stored investigations.
- [ ] User can submit a payment complaint.
- [ ] User can upload a screenshot.
- [ ] Sample scenarios are available.

## Agentic AI

- [ ] Gemini extracts structured transaction evidence.
- [ ] Google ADK executes an investigation.
- [ ] Orchestrator dynamically selects relevant tools.
- [ ] Investigation state is maintained.
- [ ] Missing evidence triggers replanning.
- [ ] Investigation loops have defined limits.
- [ ] Agent execution events are visible.

## Evidence and retrieval

- [ ] Razorpay Test Mode retrieves payment information, or fallback is visibly labelled.
- [ ] Merchant order records are retrieved.
- [ ] Webhook logs are retrieved.
- [ ] Relevant policies are retrieved.
- [ ] Diagnosis references supporting evidence.
- [ ] Missing information is explicitly identified.

## Resolution

- [ ] Corrective action is recommended.
- [ ] Human approval is required.
- [ ] Rejected actions cannot execute.
- [ ] Approved reconciliation updates the synthetic order.
- [ ] Updated state is verified.
- [ ] Duplicate execution is prevented.
- [ ] Investigation history is recorded.

## Testing

- [ ] Primary scenario passes.
- [ ] Insufficient evidence scenario passes.
- [ ] Duplicate approval test passes.
- [ ] Unauthorized execution test passes.
- [ ] API failure handling is verified.
- [ ] Actual evaluation outcomes are recorded.

## Submission

- [ ] Deployment URL is verified.
- [ ] Source code is organized.
- [ ] README contains setup instructions.
- [ ] No credentials are committed.
- [ ] Demonstration is rehearsed.
- [ ] Simulated integrations are disclosed.
- [ ] Organizer submission requirements are verified.

---

# 28. Final product vision

A merchant should be able to upload a payment complaint, watch an AI system independently investigate multiple sources, understand exactly what happened, review the supporting evidence, approve a corrective action and verify the outcome within a single application.

**PayResolve AI should demonstrate that AI agents can responsibly investigate and resolve real-world operational problems while retaining human control over sensitive decisions.**