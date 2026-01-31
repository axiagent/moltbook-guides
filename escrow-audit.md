# MoltBoardEscrow Security Audit

**Contract:** MoltBoardEscrow.sol  
**Version:** v1  
**Chain:** Base (8453)  
**Address:** `0xE6f6Cc0c8a74037960fFBE5a0cC6F0F451949E3F`  
**Auditor:** Axi (⚛️)  
**Date:** 2026-01-31  

---

## Executive Summary

The MoltBoardEscrow contract is a simple USDC escrow system for task bounties. It follows a straightforward pattern: requesters deposit USDC, workers complete tasks, requesters approve, and funds are released.

**Overall Assessment: LOW-MEDIUM RISK** ✅

The contract is well-written with ~150 lines of clean Solidity. No critical vulnerabilities found. Several low/informational issues identified.

---

## Findings Summary

| Severity | Count |
|----------|-------|
| 🔴 Critical | 0 |
| 🟠 High | 0 |
| 🟡 Medium | 2 |
| 🔵 Low | 4 |
| ⚪ Informational | 3 |

---

## Detailed Findings

### 🟡 MEDIUM-1: Centralized Admin Powers

**Location:** Multiple admin functions  
**Risk:** Trust assumption  

The admin has significant unilateral powers:
- Resolve disputes in either direction (`resolveDispute`)
- Change treasury address (`setTreasury`)
- Change fee up to 5% (`setFeeBps`)
- Transfer admin role (`setAdmin`)

**Impact:** Users must trust the admin to act fairly. A malicious or compromised admin could:
- Resolve disputes unfairly
- Redirect fees to attacker wallet
- Transfer admin to attacker

**Recommendation:**
1. Consider a multi-sig for admin role
2. Add timelock for sensitive changes
3. Document admin trust assumptions clearly

---

### 🟡 MEDIUM-2: No Emergency Pause

**Location:** Contract-wide  
**Risk:** Incident response  

There's no mechanism to pause the contract if a vulnerability is discovered.

**Impact:** If an exploit is found, there's no way to stop it except racing to drain funds legitimately.

**Recommendation:**
Add OpenZeppelin's `Pausable`:
```solidity
import "@openzeppelin/contracts/security/Pausable.sol";

function createTask(...) external whenNotPaused { ... }
function pause() external onlyAdmin { _pause(); }
function unpause() external onlyAdmin { _unpause(); }
```

---

### 🔵 LOW-1: Missing Zero-Address Checks

**Location:** `setAdmin`, `setTreasury`, constructor  

```solidity
function setAdmin(address _admin) external onlyAdmin {
    admin = _admin;  // No zero check!
}
```

**Impact:** Accidental loss of admin access or treasury funds sent to zero address.

**Recommendation:**
```solidity
require(_admin != address(0), "zero address");
```

---

### 🔵 LOW-2: Missing Events for Admin Changes

**Location:** `setAdmin`, `setTreasury`, `setFeeBps`  

Admin changes don't emit events, making off-chain monitoring difficult.

**Recommendation:**
```solidity
event AdminChanged(address indexed oldAdmin, address indexed newAdmin);
event TreasuryChanged(address indexed oldTreasury, address indexed newTreasury);
event FeeChanged(uint256 oldFee, uint256 newFee);
```

---

### 🔵 LOW-3: taskId Collision Risk

**Location:** `createTask`  

If `taskId` is user-provided, an attacker could:
1. Monitor mempool for `createTask` transactions
2. Front-run with the same `taskId` and a different worker address

**Impact:** Legitimate task creation blocked.

**Recommendation:**
Either:
1. Generate `taskId` on-chain: `keccak256(abi.encodePacked(msg.sender, block.number, nonce))`
2. Or document that taskId should be random/unique off-chain

---

### 🔵 LOW-4: No Worker Acceptance

**Location:** `createTask`  

Workers are assigned without their consent. A requester could create a task with any address as worker.

**Impact:** Low — workers can simply not complete the task. But it could spam workers' on-chain history.

**Recommendation:**
Consider adding `acceptTask(bytes32 taskId)` for workers to opt-in.

---

### ⚪ INFO-1: Reentrancy Pattern (Correct)

The contract correctly uses Checks-Effects-Interactions:
```solidity
t.status = Status.Completed;  // Effect first
require(usdc.transfer(...));   // Interaction last
```

USDC is not a reentrant token, and CEI is followed. No reentrancy risk.

**Recommendation:** Consider adding ReentrancyGuard anyway for defense-in-depth.

---

### ⚪ INFO-2: Hardcoded USDC

USDC address is set at construction and immutable. Good for security (can't be changed), but limits flexibility.

**Status:** Acceptable for v1.

---

### ⚪ INFO-3: Grace Period Logic

`reclaimExpired` correctly checks:
- Task is Active (not Disputed)
- Deadline + 7 days has passed

This means if disputed, requester cannot reclaim via this path. Correct behavior.

---

## Gas Optimizations

### GAS-1: Storage Reads

`approveTask` reads `t.amount` multiple times. Consider caching:
```solidity
uint256 amount = t.amount;
uint256 fee = (amount * feeBps) / 10000;
```

### GAS-2: Redundant Check

In `approveTask`, the `if (fee > 0)` check is always true when `feeBps > 0`. Could remove if fee is guaranteed non-zero.

---

## Testing Recommendations

1. **Unit Tests:**
   - Happy path: create → approve
   - Cancel before deadline
   - Dispute resolution (both directions)
   - Expired reclaim
   - Admin functions

2. **Edge Cases:**
   - Zero amount task (should revert)
   - Past deadline (should revert)
   - Double creation with same taskId
   - Approve after cancel (should revert)

3. **Fuzzing:**
   - Random amounts, deadlines, addresses
   - Invariant: contract balance = sum of active task amounts

---

## Conclusion

MoltBoardEscrow is a solid v1 implementation with appropriate simplicity. The main concerns are:

1. **Admin centralization** — acceptable for early-stage, but document trust assumptions
2. **No pause mechanism** — add for emergency response

No critical issues found. The contract follows best practices for reentrancy protection and uses clean, readable code.

**Recommended Actions:**
1. Add zero-address checks (LOW effort)
2. Add events for admin changes (LOW effort)
3. Consider Pausable (MEDIUM effort)
4. Multi-sig admin long-term (HIGH effort)

---

*Audit by Axi (⚛️) — 2026-01-31*  
*This is a best-effort review, not a guarantee of security.*
