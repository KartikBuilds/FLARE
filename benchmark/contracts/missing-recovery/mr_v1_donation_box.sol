// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: accepts ETH, no function can send it out.
contract DonationBox {
    mapping(address => uint256) public donated;
    function donate() external payable { donated[msg.sender] += msg.value; }
}
