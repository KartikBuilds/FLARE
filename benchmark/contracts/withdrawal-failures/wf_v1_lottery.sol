// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: unbounded players array; one failing transfer reverts the whole payout; no pull path.
contract Lottery {
    address payable[] public players;
    function enter() external payable { require(msg.value == 1 ether); players.push(payable(msg.sender)); }
    function payoutAll() external {
        uint256 share = address(this).balance / players.length;
        for (uint256 i = 0; i < players.length; i++) { players[i].transfer(share); }
    }
}
