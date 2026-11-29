// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// CLEAN: owner-managed deposits with a checked withdrawal for each depositor.
contract OwnedVault {
    address public owner;
    mapping(address => uint256) public balances;
    constructor() { owner = msg.sender; }
    function deposit() external payable { balances[msg.sender] += msg.value; }
    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount);
        balances[msg.sender] -= amount;
        (bool ok, ) = msg.sender.call{value: amount}("");
        require(ok);
    }
}
