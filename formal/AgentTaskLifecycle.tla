---------------- MODULE AgentTaskLifecycle ----------------
EXTENDS Naturals

(***************************************************************************)
(* Abstract local task lifecycle used by the A2A study adapter. This model  *)
(* checks lifecycle state transitions and bounded artifact count only. It  *)
(* is NOT the official A2A protocol specification or its wire data model.  *)
(***************************************************************************)

CONSTANT MaxArtifacts
ASSUME MaxArtifacts \in Nat
ASSUME MaxArtifacts > 0

States == {"submitted", "working", "input-required", "auth-required",
           "completed", "failed", "canceled", "rejected"}
TerminalStates == {"completed", "failed", "canceled", "rejected"}

VARIABLES state, artifactCount, revision
vars == <<state, artifactCount, revision>>

Init ==
    /\ state = "submitted"
    /\ artifactCount = 0
    /\ revision = 0

Start ==
    /\ state = "submitted"
    /\ state' = "working"
    /\ UNCHANGED artifactCount
    /\ revision' = revision + 1

RequestInput ==
    /\ state = "working"
    /\ state' = "input-required"
    /\ UNCHANGED artifactCount
    /\ revision' = revision + 1

RequestAuth ==
    /\ state = "working"
    /\ state' = "auth-required"
    /\ UNCHANGED artifactCount
    /\ revision' = revision + 1

Resume ==
    /\ state \in {"input-required", "auth-required"}
    /\ state' = "working"
    /\ UNCHANGED artifactCount
    /\ revision' = revision + 1

AttachArtifact ==
    /\ state = "working"
    /\ artifactCount < MaxArtifacts
    /\ artifactCount' = artifactCount + 1
    /\ UNCHANGED state
    /\ revision' = revision + 1

Complete ==
    /\ state = "working"
    /\ state' = "completed"
    /\ UNCHANGED artifactCount
    /\ revision' = revision + 1

Fail ==
    /\ state \in {"submitted", "working", "input-required", "auth-required"}
    /\ state' = "failed"
    /\ UNCHANGED artifactCount
    /\ revision' = revision + 1

Cancel ==
    /\ state \in {"submitted", "working", "input-required", "auth-required"}
    /\ state' = "canceled"
    /\ UNCHANGED artifactCount
    /\ revision' = revision + 1

Reject ==
    /\ state \in {"submitted", "input-required", "auth-required"}
    /\ state' = "rejected"
    /\ UNCHANGED artifactCount
    /\ revision' = revision + 1

Next ==
    \/ Start
    \/ RequestInput
    \/ RequestAuth
    \/ Resume
    \/ AttachArtifact
    \/ Complete
    \/ Fail
    \/ Cancel
    \/ Reject

Spec == Init /\ [][Next]_vars

TypeOK ==
    /\ state \in States
    /\ artifactCount \in 0..MaxArtifacts
    /\ revision \in Nat

ArtifactsHaveBound == artifactCount <= MaxArtifacts
RevisionCoversArtifacts == revision >= artifactCount

====
