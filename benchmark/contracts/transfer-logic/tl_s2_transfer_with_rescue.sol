// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: transfer() payout, but the owner has a call-based rescue path.
contract RescueEscrow {
    address payable public owner;
    mapping(address => uint256) public deposits;
    constructor() { owner = payable(msg.sender); }
    function deposit() external payable { deposits[msg.sender] += msg.value; }
    function release() external {
        uint256 a = deposits[msg.sender];
        deposits[msg.sender] = 0;
        payable(msg.sender).transfer(a);
    }
    function rescue() external {
        require(msg.sender == owner);
        (bool ok, ) = owner.call{value: address(this).balance}("");
        require(ok);
    }
}
