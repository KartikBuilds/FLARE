// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: receive() takes ETH, nothing sends it out.
contract Sink {
    uint256 public received;
    receive() external payable { received += msg.value; }
}
