// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// CLEAN: minimal token, no ETH, no external calls.
contract SimpleToken {
    mapping(address => uint256) public balanceOf;
    constructor() { balanceOf[msg.sender] = 1000; }
    function transfer(address to, uint256 amount) external returns (bool) {
        require(balanceOf[msg.sender] >= amount);
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        return true;
    }
}
