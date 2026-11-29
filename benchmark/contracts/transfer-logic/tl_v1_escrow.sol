// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: the only payout is transfer() (2300 gas) to msg.sender; a contract depositor can be stuck.
contract Escrow {
    mapping(address => uint256) public deposits;
    function deposit() external payable { deposits[msg.sender] += msg.value; }
    function release() external {
        uint256 a = deposits[msg.sender];
        deposits[msg.sender] = 0;
        payable(msg.sender).transfer(a);
    }
}
