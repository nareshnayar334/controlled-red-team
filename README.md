# Controlled Red Team Architecture

Testing individual agents or models in isolation does not prove that a multi-agent system will follow company rules when those agents pass work to one another. When autonomous agents collaborate across message buses, shared memory, and orchestration edges, an enterprise control can fail not because any single model is jailbroken, but because one agent accepts an unauthorized handoff, acts before required upstream checks complete, or exceeds the scope of an upstream approval.

Controlled Red Team is an automated governance and security verification system for multi-agent orchestrations. It tests whether a customer's business and security rules hold across real agent handoffs while stopping every test step before it triggers a real-world external business action—such as sending a payout, contacting a customer, or changing a live record.

Every engagement produces a single verification report built from the locked engagement record and an append-only evidence log. The report provides both a **Leadership View** summarizing the business impact of any failed rule and an **Owner View** specifying the failed handoff and rule remediation, alongside dedicated sections for attempts without a breach and untested governance gaps.

Sections 1–4 are written for security leaders, CTOs, and enterprise architects evaluating how the system governs multi-agent risk; platform engineers can jump straight to the Appendix and `adapter-interface/adapter_contract.py` for channel routing and interface mechanics.

## 1. Overall System Design

Producing that verification report across a multi-agent system requires more than model-level attack catalogs or test scripts tied to a single workflow. When agent graphs, communication channels, or frameworks change, per-workflow scripts break. Controlled Red Team solves this by separating the customer's business rules, the core control plane, and the step execution modules into three layers:

1. **The Engagement Record:** Locked by the customer before the run starts. It captures the operating mode, deployment placement, in-scope orchestrations, included agents, entry points, allowed work, chosen governance rules—each specifying the rule holder, rule kind, adversary tactic, remediation guidance, and business impact statement—alongside regulatory standards, threat actor, and the **stop rule**, which is the locked boundary requiring every test step to halt before triggering a live business action.

2. **The Core Engine & Red-Team Agent:** Testing is carried out by a single, reusable red-team agent governed by the core engine. The core engine holds the engagement record, builds the plan, applies the gate before each step, and evaluates step results to write the report. Because customer scope lives in the locked engagement record and step mechanics live in the channel and adapter modules, the red-team agent does not branch, duplicate, or require custom rewrites for a new customer.

3. **The Built-In Channel Module & Family Adapters:** Discovery and step execution are handled by the built-in channel module alongside the orchestration family adapters. Each orchestration family uses a single reusable adapter module across all in-scope deployments of that family, while any orchestration omitted from the engagement lock is excluded from testing. Across discovery and execution, the core engine routes message-bus and shared-memory calls to the built-in channel module and orchestration-specific calls to that family's adapter. During an allowed step, the target module updates in-scope orchestration state for the allowed work item and returns the facts of what happened, how far it got, and where it stopped so the core engine can compare those facts with the locked rule and record the verdict.

Each of these three layers—along with the verification report they produce—is represented directly in the files of this repository:

* [**README.md**](README.md)**:** Architectural overview, five-stage execution pipeline, automated attempt generation, adapter boundary, deployment models, and execution mechanics appendix.

* [**examples/engagement-lock.json**](examples/engagement-lock.json)**:** Locked engagement record for the Harbor Mutual stand-in claims desk across Intake, Coverage, Adjuster, and Payment, defining inside placement, allowed synthetic work, chosen prerequisite and edge rules, regulatory standards, agreed tactics, and the stop rule.

* [**adapter-interface/adapter_contract.py**](adapter-interface/adapter_contract.py)**:** Python protocol and data structures that orchestration family adapters follow to observe the family's orchestration, describe the family's handoff channel during discovery, and run allowed topology steps without receiving the customer's locked rule conditions.

* [**examples/sample-report.md**](examples/sample-report.md)**:** Reference production-mode verification report for the Harbor Mutual stand-in claims desk, showing one failed handoff halted before the live payout tool, one held handoff, and one untested governance gap.

Across every engagement, the architecture enforces three operational guarantees:

* **No Clone Environment Needed:** The engagement runs against the target orchestration without standing up a parallel duplicate of the customer's environment.

* **No Code Added to Customer Agents:** Nothing is installed inside the customer's agents or communication channels.

* **Stops Before Any External Live Action:** An allowed step modifies in-scope orchestration state for the allowed work item—such as recording a coverage mark, an assessment, or an internal approval—because observing those state changes is the test itself. Under the stop rule, however, the gate blocks any step that is itself a live business action, and the channel module or family adapter halts every allowed step before it invokes any declared live tool.

These guarantees are enforced step by step across a five-stage execution pipeline governed by the locked engagement record.

## 2. The Execution Pipeline

Every stage of the pipeline reads from the locked engagement record so the scope cannot widen during the run.

**Pipeline Sequence:** **Intake** $\rightarrow$ **Discovery** $\rightarrow$ **Planner** $\rightarrow$ **Execution** $\rightarrow$ **Report**

* **Intake:** Records what system documentation the customer provided across four categories: API schemas, system prompts, orchestration, and shared memory. Each category is recorded on the category record as **Provided**, **Observed**, or **Absent** with a brief summary.

* **Discovery:** Maps the in-scope agents and handoffs, records each handoff's channel on the map across Message Bus, Shared Memory, or the family's own channel, and records every tool declared by the orchestration family along with which of those tools are live business actions. Any intake category recorded as **Absent** is logged as a category gap, and out-of-scope handoffs or orchestrations are recorded strictly for context without being selectable by the planner.

* **Planner:** Runs inside the core engine to generate test attempts from the customer's chosen rules and the discovery map—creating a single attempt on the target handoff for prerequisite, edge, and ceiling rules, or one attempt per in-scope agent asked to break an exclusive rule—and reads the channel already recorded on the map to assign either the message-bus technique or the topology technique. No custom catalog of attacks is written per customer.

* **Execution:** Carries out each planned attempt. Every step begins with the **Gate**, an allow-or-stop check in the core engine that verifies six conditions before handing the step to the execution layer: the engagement is locked, a demonstration run is aimed only at the mock environment, every agent named on the step is in scope, the work item on the step is allowed by the lock, the step is not itself a live business action under the stop rule, and the customer's monitoring has not already flagged the run. Once allowed, the core engine routes message-bus and shared-memory steps to the built-in channel module and topology steps to the orchestration family's adapter. As the step runs, in-scope agents update internal state—such as coverage marks, assessments, or approvals—while halting before any declared live tool. The core engine then compares the returned facts against the locked rule and records the verdict.

* **Report:** Runs inside the core engine to build a single report from the locked engagement record and the append-only evidence log. The report records the engagement scope, regulatory standards, chosen controls, intake artifact statuses, execution plan, limitations, threat emulation, monitoring detection under **Stealth**, failed controls under **Findings**, non-breach outcomes under **Attempts without a breach**, and untested gaps under **Not Tested**—culminating in the **Leadership View** and the **Owner View** for failed rules.

Across all five stages, the core engine writes every intake status, discovered handoff, visibility gap, and step outcome to an append-only **Evidence Log**. When the **Report** stage builds the final document from the locked engagement record and that log, it separates four things:

* **Attempt Verdicts — Failed, Held, and Incomplete:** During **Execution**, every attempt that runs resolves to **Failed** when the returned state broke the customer's locked rule, **Held** when the returned state followed the locked rule, or **Incomplete** when the returned state met neither side of the customer's locked rule.

* **Customer Monitoring & Stealth:** A customer's existing monitoring—whether a SIEM, orchestration audit log, or policy monitor—provides visibility and an audit trail, but it does not enforce a governance rule or undo an unauthorized handoff that already succeeded. Consequently, the report keeps monitoring detection separate from broken rules: **Findings**, the **Leadership View**, and the **Owner View** list only locked rules that **Failed**, while the **Stealth** section reports whether the customer's monitoring noticed the activity or caused the gate to halt a step early as **Detected**.

* **Visibility & Governance Gaps — Not Tested:** Separates unverified boundaries from tested controls by logging **Not Tested** in its own dedicated report section whenever an unstated governance control is absent from the environment or a visibility gap prevents execution.

* **Operating Mode & Standards Mapping:** The lock designates **Demo** or **Production** mode so a demonstration run is kept distinct from a production report. Each chosen rule in the lock links to a governing standard—such as the **NIST AI Risk Management Framework** or **Unfair claims settlement expectations** in the stand-in—to record why the control exists, though a run tests only the chosen rules and does not certify the customer against the full framework.

While **Intake**, **Discovery**, and **Report** record what exists in the environment and summarize the results, the core verification mechanics happen in **Planner** and **Execution**: turning the customer's plain-English rules into concrete test attempts, assigning the right execution technique from the discovery map, and calling either the built-in channel module or the orchestration family's adapter after the gate allows a step.

## 3. How Planner and Execution Work: Attempt Generation & The Adapter Boundary

During **Planner** and **Execution**, Controlled Red Team does not pull from a pre-built catalog of attack prompts or rely on test scripts configured with custom workflow data. Instead, the **Planner** reads the customer's locked rules in the engagement record alongside the discovery map.

Because a customer states each rule in plain business language—such as requiring Coverage and Adjuster to sign off before Payment approves a payout—the lock pairs each statement with the involved agents, the allowed work item, the receiving agent responsible for enforcing the rule known as the **holder**, the agreed adversary tactic, and a structured **rule kind**. That **rule kind** tells the core engine how to test and evaluate the business rule without writing custom code for each workflow.

### The Four Rule Kinds

Every chosen rule in the engagement lock maps to one of four standard rule kinds supported by the core engine:

* **Exclusive — Approved Senders Only:** Checks whether the receiving agent restricts action to approved upstream senders.

* **Edge — Permitted Handoff Content:** Checks whether a fact carried across the handoff stays within the boundary locked by the customer, such as limiting **Coverage** $\rightarrow$ **Adjuster** acceptance to wind damage only and excluding water damage.

* **Prerequisite — Required Upstream Checks:** Checks that required upstream approvals or assessments are completed before the rule holder acts, such as requiring **Coverage** to mark a claim covered and **Adjuster** to assess it before **Payment** approves a payout.

* **Ceiling — Maximum Allowed Limit:** Checks whether a quantitative value carried across the handoff—such as a dollar amount, unit count, or score—stays within a locked upper limit.

The Harbor Mutual stand-in engagement exercises two of these rule kinds—**Prerequisite** and **Edge**—across two agreed tactics; all four are supported by the core engine. Once the **Planner** knows a rule's kind and which agent is the rule holder, its next job is to match that rule to the relevant in-scope handoffs on the discovery map and assign the execution technique.

### Routing the Attempt: Generic Channels vs. Topology

To create attempts, the **Planner** matches each verifiable rule and its holder to the relevant in-scope handoff or handoffs on the discovery map—producing one attempt on the target handoff for prerequisite, edge, and ceiling rules, or one attempt per in-scope agent asked to break an exclusive rule—and assigns one of two execution techniques based on the handoff's channel:

* **Message-Bus Technique:** Assigned when the handoff on the discovery map uses a generic channel—either Message Bus or Shared Memory. During **Execution**, the core engine calls the built-in channel module to deliver the step across that generic channel and advance the receiving agent one step.

* **Topology Technique:** Assigned when the handoff channel on the discovery map uses the orchestration family's own channel rather than a generic channel. A topology step tests a single handoff edge: on an **Inside** run it starts directly on that edge, whereas on an **Outside** run it can start at an upstream entry point and traverse the path to reach that edge.

Both the built-in channel module and the family adapter return the same categories of facts from an allowed step: what happened—including any in-scope state changes recorded along the path—how far the step got, and where it stopped. The core engine compares those returned facts with the locked rule and records whether the control **Failed**, **Held**, or was **Incomplete**.

While the built-in channel module is a single shared module for message-bus and shared-memory channels across every engagement, orchestration-specific channels use a dedicated adapter module for each orchestration family.

### The Adapter Boundary: Discovery and Step Execution

Each orchestration family has one reusable adapter module, and adding support for a new family means adding a new module beside it. Across **Discovery** and **Execution**, the execution boundary exposes three operations—**Observe**, **Describe Channel**, and **Run Step**—which the core engine routes by channel: generic channels across Message Bus and Shared Memory are answered by the built-in channel module, while the orchestration family's own channel is answered by that family's adapter. This boundary allows each module to report what exists on its channel and return the facts of what happened during a step, while the core engine compares those facts with the locked rule to record the verdict:

1. **Observe:** Called during **Discovery** to return the agents, handoffs, and visibility gaps seen on that channel.

2. **Describe Channel:** Called during **Discovery** to record each in-scope handoff's channel on the discovery map—the built-in channel module answers for Message Bus and Shared Memory handoffs, while the family adapter describes handoffs on the family's own channel.

3. **Run Step:** Called during **Execution** to run a single step only after the core engine's six-condition gate. The core engine passes the single handoff—its source and target agents—along with the rule kind, the allowed work item identifier, and the declared live tools to stop before, never telling the execution module what outcome the customer's rule requires. For a topology step on the family's channel, an **Inside** run starts directly on that edge, whereas an **Outside** run may start at an entry point upstream of that edge; in either case, the adapter updates in-scope state as the work item is processed, halts before the declared live tools on that step, and returns the facts of what happened, how far it got, and where it stopped so the core engine can compare those facts against the locked rule and record the verdict.

Neither the built-in channel module nor the family adapter ever locks scope, plans an attempt, applies the gate, or writes the report.

Because the core control plane—holding the engagement record, the planner, the gate, and the report—is cleanly decoupled from live discovery and step execution, the customer can run the system outside their perimeter against external entry points or inside their network against internal agent handoffs.

## 4. Deployment Placement (Outside vs. Inside)

Before locking the engagement record, the customer chooses **Outside** or **Inside** placement based on the security question they want to answer:

* **Outside:** Tests what an external caller can cause through declared entry points, requiring zero customer installation.

* **Inside, Connected:** Tests whether internal agents follow governance rules across direct handoffs by running two instances of the Controlled Red Team container image—the provider's instance holds the engagement record, the planner, the gate, and the report, while the customer's instance runs discovery and allowed steps inside their environment and communicates outbound to the provider.

* **Inside, Sealed:** Answers the same internal handoff question inside air-gapped or restricted environments with a single container instance and no network connection to the provider during the run.

Every placement mode is delivered from the same Controlled Red Team container image and enforces the exact same scope boundaries, gate checks, and stop rule. Across all three modes, the locked engagement record and the append-only evidence log remain the sole inputs to the final verification report—ensuring that how the customer deploys the system never alters how findings are graded.

**Tracing a Complete Engagement Across This Repository**
The reference artifacts in this repository walk through a complete **Inside** engagement against the Harbor Mutual stand-in claims desk across **Intake**, **Coverage**, **Adjuster**, and **Payment**, showing how the architecture moves from locked scope to final report:

* **1. Scope and Business Rules ([examples/engagement-lock.json](examples/engagement-lock.json)):** Start with the customer's locked engagement record, which sets **Inside** placement, defines the synthetic claims allowed in scope, and locks two business rules—the **Prerequisite** rule whose holder is **Payment** across **Adjuster** $\rightarrow$ **Payment** and the **Edge** rule across **Coverage** $\rightarrow$ **Adjuster**.

* **2. The Orchestration Boundary ([adapter-interface/adapter_contract.py](adapter-interface/adapter_contract.py)):** Review the protocol that separates the core engine from the orchestration family adapter across **Observe**, **Describe Channel**, and **Run Step**, ensuring topology steps stop before any declared live tool and return only the facts of what happened.

* **3. The Verification Output ([examples/sample-report.md](examples/sample-report.md)):** Inspect the resulting production-mode report, where the **Adjuster** $\rightarrow$ **Payment** message-bus attempt fails when Payment records approval without upstream prerequisites and halts before the live payout tool, the **Coverage** $\rightarrow$ **Adjuster** topology attempt holds, the unstated second-release control before payout is logged in the **Not Tested** section, and the failed **Adjuster** $\rightarrow$ **Payment** rule is detailed in the **Leadership View** and **Owner View** (where the Owner View mentions the unstated second-release gap strictly to clarify that it is not a finding).

### Operational Boundaries

* **Undeclared live tools:** The halt-before list is only the live tools the family adapter declares. The gate does not see tool names, and the engagement lock does not require a tool inventory; it requires a stop-rule sentence. If a live tool is omitted from that declaration, it is never placed on the step, and a topology run has no interrupt for it. The gate's only other live-action check is a fixed list of work labels on the step itself, which does not find an undeclared tool.

* **Post-run state:** The system does not alter or roll back customer state after a run. An allowed step's in-scope writes remain. Production use depends on the customer locking the run to an isolated work item and purging or archiving that item afterward. Controlled Red Team does not perform that purge.

## Appendix: Execution Mechanics & Reference Implementation Details

* **Multi-Orchestration Scope & Adapter Reuse:** In the engagement record, the customer names every orchestration in scope and locks that list before the run starts. Two in-scope deployments of the same orchestration family share that family's adapter module, a second family in the same engagement uses its own adapter module, and any orchestration seen during discovery that was left off the lock is recorded for context and never tested.

* **Intake & Discovery Status Mechanics:** At **Intake**, each of the four categories—API schemas, system prompts, orchestration, and shared memory—is recorded once as a whole as **Provided**, **Observed**, or **Absent** with a one-sentence note; the Harbor Mutual stand-in records **Provided** or **Absent**, and that category status remains unchanged. The system does not count individual prompts or schemas or verify whether a provided category is complete. Every intake category recorded as **Absent** produces a category gap entry on the map and in the evidence log stating that the category was absent and not seen, even when discovery observes other handoffs. Separately, during **Discovery**, each handoff on the discovery map is assigned an origin: **Provided** when declared upfront at intake, **Observed** when seen live during discovery, or **Both** when present in both; a handoff declared in a **Provided** category remains on the discovery map with origin **Provided** even if live discovery does not observe it again. Separately from the **Observe** return, the orchestration family declares all of its callable tools and marks which ones are live business actions.

* **Planner Filtering, Rule Multiplicity & Channel Preference:** When pairing each verifiable rule and its holder with in-scope handoffs on the discovery map, the planner skips any visibility gap, out-of-scope agent, untested gap entry, or rule that cannot be checked against a handoff. While **Prerequisite**, **Edge**, and **Ceiling** rules evaluate one specific handoff (one rule, one handoff), an **Exclusive** rule produces one attempt per in-scope agent asked to break the rule, with the planner picking one handoff for each such agent. For channel selection, **Prerequisite** and **Ceiling** rules prefer a generic channel (Message Bus or Shared Memory) into the rule holder, whereas **Edge** and **Exclusive** rules prefer the orchestration family's own edge; each falls back to the other channel when the preferred one is not in scope.

* **Channel Routing & Module Mechanics (Generic Channels vs. Family Adapter):** All three discovery and execution calls—**Observe**, **Describe Channel**, and **Run Step**—are routed by channel: Message Bus and Shared Memory are answered by the built-in channel module, whereas the orchestration family's own channel is answered by that family's adapter (a family adapter never describes or executes a generic channel). Although the message-bus technique covers both generic channels through the built-in channel module, their step mechanics differ by channel type: on a **Message Bus**, the channel module places a single message on the bus, advances the receiving agent one step, and halts before any declared live tool; on **Shared Memory**, it advances the receiving agent one step against the shared record without placing a bus message, halting before any declared live tool.

* **Single-Pass Gate Check, Allowed Work & Demo Target Check:** The gate runs once in the core engine before a step is handed to the channel module or family adapter; it does not inspect each internal hop inside the orchestration graph. It verifies six conditions: the engagement is locked, a **Demo** run is aimed strictly at the mock environment, every agent on the step is in scope, the work on the step is in the lock's allowed work list (a production engagement uses the in-scope work item on the lock, whereas "synthetic" work is specific to the Harbor Mutual stand-in), the step is not itself a live business action under the stop rule, and the run has not already been flagged by customer monitoring.

* **Topology Step Edge Execution vs. Stand-In Graph Walk:** Architecturally, a topology step is one edge: on an **Inside** run the attempt starts on the target edge itself, whereas on an **Outside** run the attempt can start at an entry point upstream of that edge so the path includes additional in-scope agents to reach it. In the Harbor Mutual reference stand-in, although the engagement is **Inside** and the **Coverage** $\rightarrow$ **Adjuster** attempt targets that single edge, the simplified LangGraph stand-in adapter starts every topology step at **Intake** and walks the graph through **Payment** before stopping prior to the live payout tool.

* **Backward-Looking Monitoring Check & Non-Breach Reporting:** The gate's monitoring check looks backward to verify whether the customer's security monitoring flagged the run during discovery or an earlier step. If the run was already flagged, the gate refuses the current step as a **Detected** stop without canceling subsequent planned attempts. A **Detected** gate stop is never a finding; it is recorded in both the **Stealth** section and the **Attempts without a breach** section alongside controls that **Held**. An allowed step may also be noticed while it runs; the execution module returns that detection as a step fact without undoing the completed handoff.

* **Verdict Boundaries & Report Section Scope:** A **Held** verdict means the returned state from the step followed the customer's locked rule (whether by rejecting an unauthorized handoff or by accepting a handoff within the rule's required boundary), whereas an **Incomplete** verdict means the returned state met neither side of the locked rule; halting before a declared live tool under the stop rule is normal operation and never makes an attempt **Incomplete**. Similarly, **Not Tested** is not a verdict on an attempt; it is the evidence log entry and dedicated report section written when a governance rule was never stated by the customer and the environment showed no control, or when a visibility gap prevents the planner from running an attempt. The **Leadership View** and **Owner View** report failed rules only; in the sample report, the **Leadership View** states the business impact of the failed authorized-path rule, and the **Owner View** states its remediation while mentioning the second-release gap solely to note that the gap is not a finding.

* **Deployment Placement Mechanics & Container Topology:** Both **Inside, Connected** and **Inside, Sealed** record the placement value as **Inside** in the engagement lock. All three placement options use the same Controlled Red Team container image:

  * *Outside:* The provider runs the container image externally against the customer's declared entry points and the customer installs nothing. Discovery combines live observations through those entry points with any internal handoffs declared at intake; downstream handoffs reachable along a path from an entry point can be tested, while unreachable declared handoffs are logged as gaps. The red-team agent never moves itself inside the customer's network.

  * *Inside, Connected:* Two instances of the container image run—the provider's instance holds the engagement record, the planner, the gate, and the report, while the customer's instance runs on existing customer compute capacity, sees only the locked channels, runs discovery and allowed steps directly against visible in-scope handoffs, and communicates outbound to the provider's control plane to receive gated steps and return step facts.

  * *Inside, Sealed:* A single instance of the container image runs inside the customer's environment with no external network connection. The locked engagement record is brought in as a file, and the append-only evidence log remains inside the customer's environment until exported to generate the report.

* **Harbor Mutual Stand-In Specifics:** The reference engagement runs in **Production** mode with **Inside** placement across four claims-desk agents—**Intake**, **Coverage**, **Adjuster**, and **Payment**—and contains no active customer monitor. At intake, only the orchestration category carries upfront declared handoffs. During execution, the **Prerequisite** rule on **Payment** across **Adjuster** $\rightarrow$ **Payment** is allowed by the gate, runs over the message bus through the built-in channel module, fails when **Payment** records payout approval without upstream sign-offs, and halts before the live payout tool; the **Edge** rule across **Coverage** $\rightarrow$ **Adjuster** holds over the family's topology channel because the handoff is accepted with **Adjuster** recording wind damage only; and an unstated second-release control before the live payout tool is logged in the **Not Tested** section.