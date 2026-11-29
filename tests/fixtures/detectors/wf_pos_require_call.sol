// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract Payroll {
    address[] public staff;
    function hire() external payable { staff.push(msg.sender); }
    function run() external {
        uint256 each = address(this).balance / staff.length;
        for (uint256 i = 0; i < staff.length; i++) {
            (bool ok, ) = staff[i].call{value: each}("");
            require(ok, "fail");
        }
    }
}
