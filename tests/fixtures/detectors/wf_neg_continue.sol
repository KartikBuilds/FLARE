// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract Tolerant {
    address[] public people;
    uint256 public failures;
    function add() external payable { people.push(msg.sender); }
    function pay() external {
        uint256 each = address(this).balance / people.length;
        for (uint256 i = 0; i < people.length; i++) {
            (bool ok, ) = people[i].call{value: each}("");
            if (!ok) { failures += 1; }
        }
    }
}
