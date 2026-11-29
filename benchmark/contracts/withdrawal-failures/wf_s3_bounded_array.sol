// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: players capped at 10 so the loop is bounded.
contract BoundedLottery {
    address payable[] public players;
    function enter() external payable {
        require(players.length < 10);
        players.push(payable(msg.sender));
    }
    function payoutAll() external {
        uint256 share = address(this).balance / players.length;
        for (uint256 i = 0; i < players.length; i++) { players[i].transfer(share); }
    }
}
