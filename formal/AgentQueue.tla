---------------- MODULE AgentQueue ----------------
EXTENDS Naturals, FiniteSets

(***************************************************************************)
(* A finite lease-queue model for the reliability properties used by the   *)
(* local A2A teaching bus. This is an abstract protocol model, not a model  *)
(* of the complete A2A wire protocol or of SQLite implementation details.  *)
(***************************************************************************)

CONSTANTS Workers, Messages, MaxAttempts

ASSUME /\ Workers # {}
       /\ Messages # {}
       /\ MaxAttempts \in Nat
       /\ MaxAttempts > 0

StatusSet == {"pending", "leased", "processed", "dead"}
NoWorker == "<no-worker>"

VARIABLES status, owner, attempts
vars == <<status, owner, attempts>>

Init ==
    /\ status = [m \in Messages |-> "pending"]
    /\ owner = [m \in Messages |-> NoWorker]
    /\ attempts = [m \in Messages |-> 0]

Claim(m, w) ==
    /\ m \in Messages
    /\ w \in Workers
    /\ status[m] = "pending"
    /\ attempts[m] < MaxAttempts
    /\ status' = [status EXCEPT ![m] = "leased"]
    /\ owner' = [owner EXCEPT ![m] = w]
    /\ attempts' = [attempts EXCEPT ![m] = @ + 1]

Acknowledge(m, w) ==
    /\ m \in Messages
    /\ w \in Workers
    /\ status[m] = "leased"
    /\ owner[m] = w
    /\ status' = [status EXCEPT ![m] = "processed"]
    /\ owner' = [owner EXCEPT ![m] = NoWorker]
    /\ UNCHANGED attempts

Fail(m, w) ==
    /\ m \in Messages
    /\ w \in Workers
    /\ status[m] = "leased"
    /\ owner[m] = w
    /\ status' = [status EXCEPT ![m] = IF attempts[m] >= MaxAttempts THEN "dead" ELSE "pending"]
    /\ owner' = [owner EXCEPT ![m] = NoWorker]
    /\ UNCHANGED attempts

Next ==
    \/ \E m \in Messages: \E w \in Workers: Claim(m, w)
    \/ \E m \in Messages: \E w \in Workers: Acknowledge(m, w)
    \/ \E m \in Messages: \E w \in Workers: Fail(m, w)

Spec == Init /\ [][Next]_vars

TypeOK ==
    /\ status \in [Messages -> StatusSet]
    /\ owner \in [Messages -> (Workers \cup {NoWorker})]
    /\ attempts \in [Messages -> 0..MaxAttempts]

TerminalHasNoOwner ==
    \A m \in Messages:
        status[m] \in {"processed", "dead"} => owner[m] = NoWorker

LeaseHasExactlyOneOwner ==
    \A m \in Messages:
        (status[m] = "leased") <=> (owner[m] \in Workers)

AttemptsNeverExceedBound ==
    \A m \in Messages: attempts[m] \in 0..MaxAttempts

====
