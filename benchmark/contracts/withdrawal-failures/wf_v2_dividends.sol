// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: unbounded holders; require(send) inside the loop; no per-holder withdrawal.
contract Dividends {
    address payable[] public holders;
    function join() external payable { holders.push(payable(msg.sender)); }
    function distribute() external {
        uint256 per = address(this).balance / holders.length;
        for (uint256 i = 0; i < holders.length; i++) { require(holders[i].send(per)); }
    }
}
