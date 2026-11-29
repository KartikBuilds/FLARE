// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: collects ETH; finish() looks like a payout but sends nothing.
contract Crowdsale {
    address public owner;
    uint256 public raised;
    mapping(address => uint256) public contributions;
    constructor() { owner = msg.sender; }
    function buy() external payable { contributions[msg.sender] += msg.value; raised += msg.value; }
    function finish() external view { require(msg.sender == owner); }
}
